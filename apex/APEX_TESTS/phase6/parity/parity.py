#!/usr/bin/env python3
"""parity.py - Phase 6 gap G3: the SUT-P <-> SUT-R parity comparator (X-PAR, VP-C3, VP-C4, VP-R7).

VALIDATION_PLAN (VP) §1.2 as amended by DEV-37, DEV-51 and DEV-56 (drawings), §3.1 VP-C3 (DEV-56/57: no M22/M23;
dqCode per ARCH §20.2 R-106 item 12; the class-14 key), VP-C4, §3.2 VP-R7, §4.2 X-PAR and AC-3. It compares a PineTS
run of SUT-P (run_stress.mjs result JSON or run_pinets.mjs output) with a SUT-R run (sutr_engine.run output, a
run_python_ref.py result file, or a run_plain.py --dump file):

  * integers, states, keys and flags exactly; floats within 1e-9 * max(1, |x_R|); na == na;
  * dq / newMask / gateBits unpacked (R-106 item 12, R-73) and compared per subsystem or bit;
  * alerts as multisets of (bar, message), plus (class, side, key) when both sides carry them (SUT-P carries them only
    through the probe's alert mask / key plots, which are compared as M24 series);
  * drawings as end-of-run object sets for the DOL-only list of DEV-56, after DEV-51's rules: hidden objects of a
    fixed-count pool (na coordinates) are dropped, and a label styled above / below the bar is compared on
    (x, yloc, text). Label text is cut to 80 characters on both sides (run_stress.mjs keeps 80).

Every residual is classified: (c) "nine-digit comparison" when SUT-R re-run with sutr_engine.RAW_COMPARE reproduces
SUT-P's value on that bar (DEV-51, ARCH §20.2 R-72), counted per module; (c) R-1...R-15 when the residual is named in
a --residuals file (OT §5 register, DEV-37/38); (a), (b) or (d) only from a --residuals triage entry, because that is
a judgement against ARCH, not a mechanical test. Anything else is "unclassified" and fails X-PAR (§1.2: only (c) may
remain, and it must be named).

Titles come from title_map_sutr.json; the single naming source is validation/stress/contracts/apex.json, whose
probe_titles fix the plots of phase5/probes/S20_t5_probe.pine (R-73: the comparison layer maps titles, never values).
A title that the map names but the run lacks is a title-map miss, reported and never passed. The reverse holds too:
every plot of the SUT-P run and every contract title must be named in the map; one that is not is listed
(unmapped_p_plots, contract_unmapped) and X-PAR cannot be PASS. A contract title that the run does not carry is listed
(contract_missing_in_run) with the same effect. A mapped title without a SUT-R field is NOT RUN, never dropped.

The R-148 hold fields (map key "hold") are compared like any other series. While the SUT-R run carries none of them the
rows are NOT RUN with cause "SUT-R hold pending" (DEV-73).

Independence: SUT-R is imported read-only from apex/APEX_TESTS/phase6/ref (no bytecode written). This file never
reads apex/APEX_ULTIMATE.pine; mode coverage reads the plot titles (nothing else) of a probe file given by --probe.

Modes (stdlib + the SUT-R import; $PY -I parity.py ...):
  compare  --p P.json --r R.json [--r-raw RAW.json] [--candles C.json --scenario S.json] ...   one pair of runs
  stress   --results DIR --manifest M.json --out OUT.json [--dry-run] [--tag-p T --tag-r T] [--only S01,...]
           the runner plug-in (suite.json "parity"); SUT-R is re-run in process per scenario (records, alerts with
           keys, drawings with roles, the M13 Phase A series for VP-R7), RAW_COMPARE lazily when residuals exist
  vpc3     --reports A.json B.json ... --out OUT.json   VP-C3's dataset rule over per-dataset compare reports
  coverage [--contract C.json] [--probe PROBE.pine] [--p RUN.json] [--out O.json]   contract / probe / run titles
           against the map: 0 = every title named (and the title sets agree), 1 = some are not. Says nothing on parity
Exit codes (runner plug-in contract): 0 PASS, 1 FAIL, 3 NOT RUN / INCOMPLETE / "PASS under R-14", 2 usage or input error.
"""
from __future__ import annotations

import argparse
import collections
import functools
import gzip
import json
import math
import os
import re
import sys
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
P6 = os.path.dirname(HERE)
REF = os.path.join(P6, "ref")
ROOT = os.path.normpath(os.path.join(P6, "..", "..", ".."))
MAP_PATH = os.path.join(HERE, "title_map_sutr.json")
CONTRACT_PATH = os.path.join(ROOT, "apex", "validation", "stress", "contracts", "apex.json")
SCHEMA = "p6-parity/1"
TOL = 1e-9
DRY_LABEL = "DRY RUN, not a Phase 6 result"
C9 = "c:nine-digit comparison"
C98 = "c:R-72 and R-15"                                    # DEV-98: the whole-run re-run with both named engine differences
REGISTER = tuple(f"R-{k}" for k in range(1, 16))           # OT §5 register R-1...R-15 (DEV-37, DEV-83)
EXACT = ("int", "state", "flag", "key")
SLOT_KIND = "set"                                          # one multiset of members per bar (p_slots)
Partly = collections.namedtuple("Partly", "n members")     # DEV-94: SUT-P counts n members and has slots for fewer (R-93)
OVERFLOW = ("overflow",)                                   # more members than slots: the set is unrecorded on both sides
HOLD_PENDING = "SUT-R hold pending"                        # DEV-73
SAMPLE = 5
PASS, FAIL, NOT_RUN, INCOMPLETE, OOS = "PASS", "FAIL", "NOT RUN", "INCOMPLETE", "OUT OF SCOPE"
NAP = "NOT APPLICABLE"
NEX = "NOT EXERCISED"                                      # DEV-92: equal, but without a value on either side: never a pass
_NR = "no request returns it: a confirmation close time and the row's ATR are inputs of SUT-R's own reconstruction (ARCH §20.2 R-157 a)"
# The only rows that may read NOT APPLICABLE (DEV-89), by name. A map that marks any other row is refused.
NOT_APPLICABLE = {**{k: _NR for k in ("R1.H.phC", "R1.H.plC", "R2.S.phC", "R2.S.plC", "R1.H.fvC", "R1.H.fvA")},
                  "band.q50": "not an output: the displayed band has two edges, its median is neither drawn nor printed (ARCH §20.2 R-157 b)"}
P2 = "p2 "                                                 # title prefix of parity/p2_probe.pine (DEV-89)
P15 = "PASS with R-15"                                     # a series equal only after the mechanical R-15 test (DEV-88, DEV-95)
P98 = "PASS with R-72 and R-15"                            # DEV-98: equal only to that re-run
NAMED = (P15, P98)                                         # a pass that names its cause beside every family
P14 = "PASS under R-14"                                    # equal only after the mechanical R-14 rule: never a plain PASS
R14_PINETS = "0.13.1"                                      # the PineTS version whose source section 6a follows


class ParityError(RuntimeError):
    """Bad input (exit 2)."""


# =====================================================================================================================
# 1. Values
# =====================================================================================================================
def nv(v: Any) -> Any:
    """Normalise one exported value: None / NaN -> None (na), bool -> int, 'Inf' -> inf, lists -> tuples."""
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return None if math.isnan(v) else v
    if isinstance(v, str):
        if v in ("Inf", "Infinity"):
            return math.inf
        if v in ("-Inf", "-Infinity"):
            return -math.inf
        try:
            f = float(v)
        except ValueError:
            return v
        return None if math.isnan(f) else f
    if isinstance(v, Partly):
        return Partly(v.n, nv(v.members))
    if isinstance(v, (list, tuple)):
        return tuple(nv(x) for x in v)
    if hasattr(v, "item"):                                   # numpy scalar
        return nv(v.item())
    return v


def same(kind: str, p: Any, r: Any) -> bool:
    """§1.2: exact for int/state/flag/key, |p - r| <= 1e-9 * max(1, |r|) for floats, na == na."""
    p, r = nv(p), nv(r)
    if p is None or r is None:
        return p is None and r is None
    if kind == SLOT_KIND:
        return same_set(p, r)
    if isinstance(p, tuple) or isinstance(r, tuple) or isinstance(p, str) or isinstance(r, str):
        return p == r
    if kind == "float":
        if math.isinf(p) or math.isinf(r):
            return p == r
        return abs(p - r) <= TOL * max(1.0, abs(r))
    return float(p) == float(r)


def _same_member(a: Any, b: Any) -> bool:
    a, b = a if isinstance(a, tuple) else (a,), b if isinstance(b, tuple) else (b,)
    return len(a) == len(b) and all(same("float", x, y) for x, y in zip(a, b))


def same_set(p: Any, r: Any) -> bool:
    """Equal multisets of members: a one-to-one matching with every element equal (§1.2 float rule; an integer element
    is far from its neighbours at that tolerance except beyond 1e9, where it is required to be exact)."""
    if not isinstance(p, tuple) or not isinstance(r, tuple) or isinstance(r, Partly):
        return False
    if isinstance(p, Partly):                               # DEV-94: equal counts, and every exported member is one of SUT-R's own
        if any(isinstance(x, str) for x in r) or p.n != len(r) or not len(p.members) < p.n:
            return False
        return _matched(p.members, r)
    if any(isinstance(x, str) for x in p + r):              # overflow / malformed slots: equal only when identical
        return p == r and p == OVERFLOW
    return len(p) == len(r) and _matched(p, r)


def _matched(p: Sequence[Any], r: Sequence[Any]) -> bool:
    """Each member of p equals a member of r of its own (multiplicity counts)."""
    left = list(r)
    for m in p:
        for k, q in enumerate(left):
            if _same_member(m, q) and _int_exact(m, q):
                del left[k]
                break
        else:
            return False
    return True


def _int_exact(a: Any, b: Any) -> bool:
    a, b = a if isinstance(a, tuple) else (a,), b if isinstance(b, tuple) else (b,)
    for x, y in zip(a, b):
        if x is None or y is None:
            continue
        if float(x).is_integer() and float(y).is_integer() and x != y:
            return False
    return True


def jsonable(v: Any) -> Any:
    v = nv(v)
    if isinstance(v, tuple):
        return [jsonable(x) for x in v]
    if isinstance(v, float) and math.isinf(v):
        return "Inf" if v > 0 else "-Inf"
    return v


def digit(v: Any, base: int, j: int, n: Optional[int] = None) -> Any:
    """Digit j (base 4: dq states, R-106 item 12) or bit j (base 2: newMask, gateBits) of a packed code; na stays na.
    With `n`, the number of digits the code has, a larger code is not a packed code: its extra part is never dropped."""
    v = nv(v)
    if v is None or isinstance(v, (tuple, str)):
        return v
    if float(v) != int(v) or v < 0:
        return ("not a packed code", v)
    if n is not None and v >= base ** n:
        return ("beyond the packed digits", v)
    return (int(v) // base ** j) % base


# =====================================================================================================================
# 2. Runs (one side each)
# =====================================================================================================================
def read_json(path: str) -> Any:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


class Side:
    """One run: series by plot title and by SUT-R record name, alerts, end-of-run drawings, M13 Phase A series."""

    def __init__(self, label: str, n: int, *, times: Optional[Sequence[Any]] = None,
                 plots: Optional[Dict[str, list]] = None, records: Optional[Dict[str, list]] = None,
                 alerts: Optional[list] = None, drawings: Optional[dict] = None, kind: str = "",
                 meta: Optional[dict] = None, htf: Optional[Dict[str, list]] = None) -> None:
        self.label, self.n, self.kind = label, int(n), kind
        self.times = [int(t) for t in times] if times is not None else None
        self.plots = dict(plots or {})
        self.records = dict(records or {})
        self.alerts = list(alerts) if alerts is not None else None
        self.drawings = drawings
        self.meta = dict(meta or {})
        self.htf = dict(htf or {})
        for name, col in list(self.plots.items()) + list(self.records.items()):
            if len(col) != self.n:
                raise ParityError(f"{label}: series {name!r} has {len(col)} values, the run has {self.n} bars")

    def plot(self, title: Optional[str]) -> Optional[list]:
        return self.plots.get(title) if title else None

    def rec(self, name: Optional[str], title: Optional[str] = None) -> Optional[list]:
        """SUT-R lookup: record field, else its plot title (run_python_ref files carry plots only)."""
        if not name:
            return None
        if name in self.records:
            return self.records[name]
        if title and title in self.plots:
            return self.plots[title]
        return self.plots.get(name)


def _candle_times(candles: Any) -> Optional[List[int]]:
    if isinstance(candles, list) and candles and isinstance(candles[0], dict):
        k = "openTime" if "openTime" in candles[0] else ("time" if "time" in candles[0] else None)
        return [int(c[k]) for c in candles] if k else None
    return None


def side_from_engine(out: dict, label: str = "SUT-R", times: Optional[Sequence[int]] = None,
                     htf: Optional[Dict[str, list]] = None) -> Side:
    rec = out.get("records") or {}
    n = len(next(iter(rec.values()))) if rec else len(next(iter((out.get("plots") or {"": []}).values())))
    if times is None and isinstance(out.get("ohlc"), dict):
        times = out["ohlc"].get("time")
    alerts = out.get("alerts")
    meta = dict(out.get("meta") or {})
    kind = "sutr-dump" if "plots" not in out else "sutr-engine"
    return Side(label, n, times=times, plots=out.get("plots"), records=rec, alerts=alerts,
                drawings=out.get("drawings"), kind=kind, meta={k: meta.get(k) for k in ("sutr_version", "tf", "symbol",
                                                                                         "mode", "H", "skip") if k in meta},
                htf=htf)


def _pinets_alerts(alerts: Optional[list], label: str) -> Optional[list]:
    """run_pinets.mjs names an alert's bar "bar_index"; run_stress.mjs and SUT-R name it "bar"."""
    if alerts is None:
        return None
    out = []
    for a in alerts:
        b = a.get("bar", a.get("bar_index"))
        if b is None:
            raise ParityError(f"{label}: an alert event without a bar index: {str(a)[:160]}")
        out.append(dict(a, bar=int(b)))
    return out


def load_side(src: Any, label: str, times: Optional[Sequence[int]] = None) -> Side:
    """A run from a path or a dict: run_stress.mjs / run_python_ref.py result ('full'), sutr_engine.run output
    ('records' + 'plots'), run_plain.py --dump ('records' + 'meta'), or run_pinets.mjs output ('plots' + 'times')."""
    d = read_json(src) if isinstance(src, str) else src
    if not isinstance(d, dict):
        raise ParityError(f"{label}: not a run object")
    if "full" in d:
        f = d["full"] or {}
        if not f.get("ok"):
            raise ParityError(f"{label}: the full run failed: {(f.get('error') or {}).get('message', '?')[:200]}")
        meta = {k: d.get(k) for k in ("id", "tag", "script", "script_sha256", "contract", "implementation", "pinets", "mintick")}
        return Side(label, len(f["times"]), times=f["times"], plots=f.get("plots"), alerts=f.get("alerts"),
                    drawings=f.get("drawings"), kind="stress:" + str(d.get("implementation") or "pinets"), meta=meta)
    if "records" in d:
        return side_from_engine(d, label, times)
    if "plots" in d and "times" in d:
        dr = d.get("drawings")                              # run_pinets.mjs --drawings: object lists; without it, counts
        dr = dr if isinstance(dr, dict) and all(isinstance(v, list) for v in dr.values()) else None
        return Side(label, len(d["times"]), times=d["times"], plots=d["plots"], alerts=_pinets_alerts(d.get("alerts"), label),
                    drawings=dr, kind="pinets", meta=d.get("meta"))
    raise ParityError(f"{label}: unknown run shape (keys {sorted(d)[:8]})")


def align(P: Side, R: Side, warmup: int = 0) -> List[Tuple[int, int, int]]:
    """(bar, i_P, i_R) for every compared bar: on common bar times when both sides carry times, else by index (equal
    lengths required). bar = SUT-P's bar index. Bars before `warmup` (the declared warm-up, §1.2) are left out."""
    if P.times is not None and R.times is not None:
        ri = {t: j for j, t in enumerate(R.times)}
        pairs = [(i, i, ri[t]) for i, t in enumerate(P.times) if t in ri]
        if not pairs:
            raise ParityError("the two runs share no bar time")
    else:
        if P.n != R.n:
            raise ParityError(f"no bar times to align on and different lengths ({P.n} vs {R.n})")
        pairs = [(i, i, i) for i in range(P.n)]
    return [x for x in pairs if x[0] >= warmup]


# =====================================================================================================================
# 3. Title map
# =====================================================================================================================
def load_map(path: Optional[str] = None, overlay: Optional[str] = None,
             p_titles: Optional[Dict[str, str]] = None) -> dict:
    """The title map, optionally with an overlay (e.g. the temporary S11 one) and fixed SUT-P titles {id: title}
    (contracts/apex.json once S20 fixes them; R-73)."""
    m = read_json(path or MAP_PATH)
    m = json.loads(json.dumps(m))
    m["overlay"] = None
    if overlay:
        ov = (m.get("overlays") or {}).get(overlay)
        if ov is None:
            raise ParityError(f"no overlay {overlay!r} in the title map")
        sel = []
        for e in m["series"]:
            if e["id"] in ov["p"]:
                e = dict(e, p=ov["p"][e["id"]], p_fixed=False, overlay=overlay)
                sel.append(e)
            elif not ov.get("only"):
                sel.append(e)
        missing = set(ov["p"]) - {e["id"] for e in m["series"]}
        if missing:
            raise ParityError(f"overlay {overlay!r} names ids the map lacks: {sorted(missing)}")
        m["series"] = sel
        m["overlay"] = {"name": overlay, "alerts": ov.get("alerts", True), "drawings": ov.get("drawings", True),
                        "about": ov.get("about", "")}
    if p_titles:
        ids = {e["id"] for e in m["series"]}
        bad = set(p_titles) - ids
        if bad:
            raise ParityError(f"--p-titles names ids the map lacks: {sorted(bad)}")
        m["series"] = [dict(e, p=p_titles[e["id"]], p_fixed=True) if e["id"] in p_titles else e for e in m["series"]]
    return m


def expand(entry: dict, unpack: dict) -> List[Tuple[dict, Any]]:
    """(row, transform) per compared series: packed kinds become one exact row per digit / bit."""
    k = entry["kind"]
    if k in unpack:
        u = unpack[k]
        sub = "int" if u["base"] > 2 else "flag"
        return [(dict(entry, id=f"{entry['id']}.{nm}", kind=sub, packed=k), (u["base"], j, len(u["names"])))
                for j, nm in enumerate(u["names"])]
    if entry.get("digits"):                                 # one mixed-radix digit [divisor, base] of a packed title
        return [(dict(entry, packed="digits"), ("P", *entry["digits"]))]
    return [(entry, None)]


def _place(v: Any, div: int, base: int) -> Any:
    v = nv(v)
    if v is None or isinstance(v, (tuple, str)):
        return v
    if float(v) != int(v) or v < 0:
        return ("not a packed code", v)
    return (int(v) // int(div)) % int(base)


def _apply(col: Optional[list], tf: Any, side: str = "P") -> Optional[list]:
    if col is None or tf is None:
        return col
    if tf[0] == "P":                                        # only SUT-P packs; SUT-R's column is the digit itself
        return [_place(v, tf[1], tf[2]) for v in col] if side == "P" else col
    return [digit(v, *tf) for v in col]


# =====================================================================================================================
# 3b. Derivations: SUT-R columns under SUT-P's layout, and SUT-P slot families as one multiset per bar
# =====================================================================================================================
def cal_key(kind: Any, keytk: Any, formt: Any) -> Any:
    """The packed level key of the probe's "hid" titles: (keyTk * 16 + kind) * 4e7 + floor(formT / 60000)."""
    if nv(kind) is None or nv(keytk) is None or nv(formt) is None:
        return None
    return (float(keytk) * 16.0 + float(kind)) * 4e7 + math.floor(float(formt) / 60000.0)


def sq_key(src: Any, kind: Any, st: Any, price: Any, mintick: Any) -> Any:
    """The packed state of the probe's "q" titles: ((src * 16 + kind) * 64 + st) * 1e9 + round(price / mintick)."""
    if any(nv(x) is None for x in (src, kind, st, price, mintick)):
        return None
    return ((float(src) * 16.0 + float(kind)) * 64.0 + float(st)) * 1e9 + math.floor(float(price) / float(mintick) + 0.5)


def _tup(v: Any) -> Optional[tuple]:
    v = nv(v)
    return v if isinstance(v, tuple) and v else None


def _hconst(which: str, H: Any) -> Any:
    """ARCH §9.2's horizon constants from SUT-R's effective H."""
    H = nv(H)
    if H is None:
        return None
    S = max(1, math.floor(H / 12.0 + 0.5))
    return {"W_g": 33 * H, "S": S, "N_cov": math.ceil(25.0 * H / S)}[which]


def r_fields(e: dict, tmap: dict) -> List[str]:
    """The SUT-R record fields a map entry reads."""
    fn = e.get("r_fn")
    if not fn:
        return [e["r"]] if e.get("r") else []
    n, a = fn[0], fn[1:]
    if n == "const":
        return []
    if n == "lin":
        return [x for x in a[0::2] if x]
    if n == "hid3":
        return list(a)
    if n == "q4":
        return list(a) + ["mintick"]
    if n == "snapkey":
        return ["hold"] + (["engine", "dolTKind", "dolTKeyTk", "dolTFormT"] if a[0] == "pvKey" else [])
    return [e["r"]] + (["mintick"] if n in ("tq", "nearq") else [])


def r_column(R: Side, e: dict, tmap: dict) -> Tuple[Optional[list], List[str]]:
    """(column, missing SUT-R fields) of a map entry. Every derivation reads SUT-R records only."""
    fn = e.get("r_fn")
    if not fn:
        col = R.rec(e["r"], e.get("r_title"))
        missing = [e["r"]] if col is None else []
    else:
        cols = {f: R.rec(f) for f in r_fields(e, tmap)}
        missing = [f for f, c in cols.items() if c is None]
        col = None if missing else _derive(fn, cols, e, tmap, R.n)
    if col is not None and e.get("mask") == "engine":
        eng = R.rec("engine")
        if eng is None:
            return None, missing + ["engine"]
        col = [v if nv(g) == 1 else None for v, g in zip(col, eng)]
    return col, missing


def _derive(fn: list, c: Dict[str, list], e: dict, tmap: dict, n: int) -> list:
    name, a, main = fn[0], fn[1:], c.get(e.get("r") or "")
    if name == "const":
        return [a[0]] * n
    if name == "above":                                     # the probe's own meaning of its flag: more members than slots (R-93)
        return [None if nv(v) is None else int(nv(v) > a[0]) for v in main]
    if name == "eq":
        return [None if nv(v) is None else int(nv(v) == a[0]) for v in main]
    if name == "hconst":
        return [_hconst(a[0], v) for v in main]
    if name == "lin":
        out = []
        for i in range(n):
            t: Any = 0
            for f, w in zip(a[0::2], a[1::2]):
                v = 1 if f is None else nv(c[f][i])
                t = None if (t is None or v is None) else t + v * w
            out.append(t)
        return out
    if name == "hid3":
        return [cal_key(k, t, f) for k, t, f in zip(*(c[x] for x in a))]
    if name == "q4":
        return [sq_key(*v) for v in zip(*(c[x] for x in a), c["mintick"])]
    if name == "elem":
        return [None if _tup(v) is None else v[a[0]] for v in main]
    if name == "present":
        return [None if _tup(v) is None else a[0] for v in main]
    if name == "tkey":
        return [None if _tup(v) is None else cal_key(v[0], v[1], v[2]) for v in main]
    if name == "tq":
        return [None if _tup(v) is None else sq_key(v[6], v[0], v[4], v[5], m) for v, m in zip(main, c["mintick"])]
    if name in ("members", "nkeys", "nearq", "dec4"):                # None = SUT-R's own overflow
        out = []
        for i, v in enumerate(main):
            v = nv(v)
            if v is None:
                out.append(OVERFLOW)
            elif name == "members":
                out.append(tuple(v))
            elif name == "nkeys":                           # the packed key of each member, as "tkey" for one object
                out.append(tuple(cal_key(*x) for x in v))
            elif name == "nearq":
                out.append(tuple(sq_key(m[0], m[1], m[2], m[3], c["mintick"][i]) for m in v))
            else:
                out.append(tuple((m[3], cal_key(m[0], m[1], m[2]), m[4], m[5]) for m in v))
        return out
    if name == "snapkey":
        ix = tmap["snap_fields"].index(a[0])
        out = []
        for i, v in enumerate(c["hold"]):
            v = nv(v)
            if a[0] == "pvKey" and nv(c["engine"][i]) != 1:
                # the probe's previous target is the previous bar's; off the engine bars nothing changes, so it is the
                # target itself
                out.append(cal_key(c["dolTKind"][i], c["dolTKeyTk"][i], c["dolTFormT"][i]))
                continue
            k = v[ix] if isinstance(v, tuple) else None
            if a[0] != "pvKey" and k is not None:
                k = k[0]
            out.append(None if k is None else cal_key(*k))
        return out
    raise ParityError(f"title map entry {e.get('id')!r}: unknown r_fn {name!r}")


def slot_titles(sl: dict) -> List[str]:
    return [sl["t"].replace("{k}", str(k)).replace("{f}", f) for k in range(int(sl["k"])) for f in (sl["f"] or [""])]


PARTLY = ("r67NearUp", "r67NearDn", "nkUp", "nkDn")        # the near sets' SUT-R fields: 32 slots per side in the S20 probe (R-93)


def p_column(P: Side, e: dict) -> Tuple[Optional[list], List[str]]:
    """(column, missing SUT-P titles). A slot family becomes one tuple of members per bar; a count above the slot number
    is OVERFLOW, or for the near sets a Partly with the exported members (DEV-94); a count that disagrees with the filled slots, or a half-filled slot, is a malformed bar (never equal)."""
    sl = e.get("p_slots")
    if not sl:
        col = P.plot(e.get("p"))
        return col, [] if col is not None else [e.get("p")]
    ts = slot_titles(sl)
    missing = [t for t in ts + [sl["n"]] if t not in P.plots]
    if missing:
        return None, missing
    cols, cnt, w = [P.plots[t] for t in ts], P.plots[sl["n"]], len(sl["f"] or [""])
    if sl.get("codes"):                                     # SUT-P's own numbers of an enumeration -> ARCH's (one to one)
        f, tr = sl["codes"]["f"], sl["codes"]["to"]
        j0 = sl["f"].index(f)
        cols = [[None if nv(x) is None else tr.get(str(int(x)), -1) for x in c] if j % w == j0 else c for j, c in enumerate(cols)]
    out: List[Any] = []
    for i in range(P.n):
        n = nv(cnt[i])
        if n is None or n != int(n) or n < 0:
            out.append(("malformed: count", str(n)))
            continue
        if n > int(sl["k"]) and e["r"] not in PARTLY:
            out.append(OVERFLOW)
            continue
        ms, bad = [], False
        for k in range(int(sl["k"])):
            v = tuple(nv(cols[k * w + j][i]) for j in range(w))
            filled = [x is not None for x in v]
            if (k < n and not any(filled)) or (k >= n and any(filled)):
                bad = True
            if k < n:
                ms.append(v if sl["f"] else v[0])
        out.append(("malformed: slots do not match the count", str(n)) if bad else tuple(ms) if n <= len(ms) else Partly(int(n), tuple(ms)))
    return out, []


def map_titles(tmap: dict) -> set:
    """Every SUT-P title the map compares or lists as NOT RUN. An out-of-scope entry compares nothing, so a title that
    only such an entry names counts as unmapped."""
    series = [e for e in tmap["series"] if e.get("scope", "IN") == "IN"]
    used = {e.get("p") for e in series} | {e.get("p") for e in tmap.get("vp_r7", {}).get("series", [])}
    for e in series:
        if e.get("p_slots"):
            used |= set(slot_titles(e["p_slots"])) | {e["p_slots"]["n"]}
    return used - {None}


def contract_titles(contract: dict) -> List[str]:
    """The exported title set a contract fixes: data_window_plots, then probe_titles in group order."""
    out = list(contract.get("data_window_plots") or [])
    for g in (contract.get("probe_titles") or {}).values():
        out += list(g)
    if contract.get("confirmed_plot") and contract["confirmed_plot"] not in out:       # DEV-78: the hook step's own plot
        out.append(contract["confirmed_plot"])
    if len(out) != len(set(out)):
        raise ParityError("the contract names a title twice: " + ", ".join(sorted(t for t, k in Counter(out).items() if k > 1)))
    return out


def probe_file_titles(path: str) -> List[str]:
    """The plot titles of a probe file: the string argument of each plot(...) call (at the line start or assigned, not in
    a comment), and nothing else of the source."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            call = re.match(r"\s*(?:(?:(?:var|varip|plot)\s+)*\w+\s*:?=\s*)?plot\(", line)
            if call:
                m = re.search(r'"([^"]+)"', line[call.end():])
                if m is None:
                    raise ParityError(f"{path}: a plot line without a literal title: {line[:80]!r}")
                out.append(m.group(1))
    return out


def coverage(tmap: dict, contract: dict, probe: Optional[Sequence[str]] = None, run: Optional[Side] = None,
             probe2: Optional[Sequence[str]] = None) -> dict:
    """Is every exported title named in the map? Compares the contract, the probe file and a run with the map and with
    each other. This is about names only; it never says anything on parity."""
    ct, used = contract_titles(contract), map_titles(tmap)
    cs = set(ct)
    noR = sorted({t for e in tmap["series"] if not e.get("r") and e.get("scope", "IN") == "IN"
                  for t in ([e["p"]] if e.get("p") else slot_titles(e["p_slots"]) if e.get("p_slots") else [])})
    out: Dict[str, Any] = {"n_contract": len(ct), "n_map": len(used), "unmapped": [t for t in ct if t not in used],
                           "map_only": sorted(t for t in used - cs if not t.startswith(P2)), "no_sutr_field": noR,
                           "no_sutp_title": sorted(e["id"] for e in tmap["series"] if not e.get("p") and
                                                   not e.get("p_slots") and e.get("scope", "IN") == "IN")}
    own = set(contract.get("data_window_plots") or []) | {contract.get("confirmed_plot")}     # not in the probe file
    if probe is not None:
        out.update(n_probe=len(probe), probe_unmapped=sorted(set(probe) - used),
                   probe_not_in_contract=sorted(set(probe) - cs), contract_not_in_probe=sorted(cs - own - set(probe)),
                   probe_duplicates=sorted(t for t, k in Counter(probe).items() if k > 1))
    if probe2 is not None:                                   # DEV-89: the second probe's titles and the map's, both ways
        p2u = {t for t in used if t.startswith(P2)}
        out.update(n_probe2=len(probe2), probe2_unmapped=sorted(set(probe2) - p2u), map_not_in_probe2=sorted(p2u - set(probe2)),
                   probe2_duplicates=sorted(t for t, k in Counter(probe2).items() if k > 1))
    if run is not None:
        out.update(n_run=len(run.plots), run_unmapped=unmapped_plots(run, tmap), run_not_in_contract=sorted(t for t in set(run.plots) - cs if not t.startswith(P2)),
                   contract_not_in_run=[t for t in ct if t not in run.plots])
    bad = ("unmapped", "map_only", "probe_unmapped", "probe_not_in_contract", "contract_not_in_probe", "probe_duplicates",
           "run_unmapped", "run_not_in_contract", "contract_not_in_run", "probe2_unmapped", "map_not_in_probe2", "probe2_duplicates")
    out["complete"] = not any(out.get(k) for k in bad)
    return out


# =====================================================================================================================
# 4. Residual classes
# =====================================================================================================================
class Residuals:
    """Named register cases and triage verdicts: {"named": [{"series", "bars" | "all", "register": "R-k", "note"}],
    "triage": [{"series", "bars" | "all", "class": "a" | "b" | "d", "note"}]}. 'series' may be an id, an id prefix
    ending in '*', "alerts" or "drawings"."""

    def __init__(self, d: Optional[dict] = None) -> None:
        d = d or {}
        self.named, self.triage = [], []
        for x in d.get("named") or []:
            if x.get("register") == "R-14" and self._hit(dict(x, bars="all"), "alerts", 0):
                raise ParityError("alerts: R-14 is compared mechanically (section 6a), an entry cannot excuse a line")
            if x.get("register") not in REGISTER:
                raise ParityError(f"named residual {x}: register must be one of R-1...R-15 (OT §5, DEV-37, DEV-83)")
            self.named.append(x)
        for x in d.get("triage") or []:
            if x.get("class") not in ("a", "b", "d"):
                raise ParityError(f"triage entry {x}: class must be a, b or d (c is mechanical or named)")
            if not x.get("note"):
                raise ParityError(f"triage entry {x}: a note citing ARCH is required")
            self.triage.append(x)

    @staticmethod
    def _hit(x: dict, sid: str, bar: int) -> bool:
        s = x.get("series", "")
        ok = sid == s or (s.endswith("*") and sid.startswith(s[:-1]))
        bars = x.get("bars", "all")
        return ok and (bars == "all" or bar in bars)

    def cls(self, sid: str, bar: int) -> Optional[str]:
        for x in self.named:
            if self._hit(x, sid, bar):
                return "c:" + x["register"]
        for x in self.triage:
            if self._hit(x, sid, bar):
                return x["class"]
        return None


def class_summary(counts: Dict[str, int]) -> str:
    if not counts:
        return "—"
    return ", ".join(f"{k} ×{v}" for k, v in sorted(counts.items()))


def only_c(counts: Dict[str, int]) -> bool:
    return all(k.startswith("c:") for k in counts)


# =====================================================================================================================
# 5. Series
# =====================================================================================================================
def compare_series(P: Side, R: Side, tmap: dict, pairs: List[Tuple[int, int, int]], *, raw: Optional[Side] = None,
                   res: Optional[Residuals] = None, r15=None, stored=None, both=None) -> List[dict]:
    res = res or Residuals()
    rows = []
    for entry in tmap["series"]:
        if na_row(entry):
            rows.append(na_row(entry))
            continue
        if entry.get("scope", "IN") != "IN":
            rows.append({"id": entry["id"], "module": entry["module"], "kind": entry["kind"], "p": entry.get("p"),
                         "r": entry.get("r"), "status": "out-of-scope", "verdict": OOS, "scope": entry["scope"]})
            continue
        for row, tf in expand(entry, tmap.get("unpack", {})):
            rows.append(_series_row(P, R, row, tf, pairs, raw, res, tmap, r15, stored, both))
    return rows


PV_TITLES = ("t5 dolWhy", "t5 T hid", "t5 Pv hid")


def pv_live(P: Side, pv: list, rv: list, pairs) -> Tuple[list, int]:
    """The prior and distance of the target shown at t-1 (R-148 "t5 Pv ..."), on the bar where that target ended (hold
    note H-10). An object that left the pool has no prior or distance: SUT-R gives na, SUT-P still prints the values the
    object held last. SUT-P's value is read as na only where SUT-R has none AND SUT-P's own exports say the hold ended
    because the target was reached (dolWhy 2) or removed (3), and another object, or none, is shown. Any other
    difference, a missing title included, stays a difference. Returns (column, number of bars read that way)."""
    cols = [P.plot(t) for t in PV_TITLES]
    if any(c is None for c in cols):
        return pv, 0
    why, shown, prev = cols
    out, k = list(pv), 0
    for _, i, j in pairs:
        if nv(rv[j]) is None and nv(pv[i]) is not None and nv(why[i]) in (2, 3) and nv(prev[i]) is not None and nv(shown[i]) != nv(prev[i]):
            out[i] = None
            k += 1
    return out, k


ETA_SIDE = {"etaStarUp": ("t5 dUp", "dUp"), "etaStarDn": ("t5 dDn", "dDn")}


def r15_setup(P: Side, R: Side, candles: Optional[list]):
    """DEV-88, the mechanical test of register R-15 on eta*. Returns f(field, i, j, pv, rv) -> bool, or None when a part is
    missing. True only when SUT-R's value is the plain formula at its own distance and SUT-P's value is the same formula
    through PineTS's storage (tools/pinets_store.py) at SUT-P's own distance, each under §1.2's tolerance. The prior cell
    is read from SUT-R's side alone, so nothing is fitted to SUT-P."""
    for q in (os.path.join(HERE, "..", "tools"), os.path.join(HERE, "..", "..", "phase5", "ref")):
        if os.path.normpath(q) not in sys.path:
            sys.path.insert(0, os.path.normpath(q))
    import numpy as np
    import pinets_store as ps
    import ref_s10_prior as s10
    h, lv, skip = nv(R.meta.get("H")), R.rec("lvr"), int(P.meta.get("skip") or 0)
    if P.kind not in ("pinets", "stress:pinets") or str(P.meta.get("pinets")) not in ps.VERSIONS or not h or lv is None or not candles:
        return None
    if len(candles) != P.n + skip or R.n != P.n:
        return None
    lvs = ps.lvr_series(*([c[k] for c in candles] for k in ("high", "low", "close")), skip)

    def test(field: str, i: int, j: int, pv: Any, rv: Any) -> bool:
        dp, dr = P.plot(ETA_SIDE[field][0]), R.rec(ETA_SIDE[field][1])
        if dp is None or dr is None or any(nv(x) is None for x in (dp[i], dr[j], pv, rv)) or not same("float", dp[i], dr[j]):
            return False
        x, l = nv(lv[j]), lvs[i + skip]
        plain = lambda r: float(s10.f_eta(np.array([float(dr[j])]), float(x) if r else 0.0, r, int(h))[0])      # noqa: E731
        cell = [r for r in (True, False) if not (r and (x is None or math.isnan(l))) and same("float", plain(r), rv)]
        return len(cell) == 1 and same("float", ps.eta_star(float(dp[i]), l if cell[0] else 0.0, cell[0], int(h), s10), pv)
    return test


# DEV-93. calS: a sum near 0 of thousands of stored probabilities. dsUp, dsDn: a rank, where two ring values that differ by less
# than the storage step are a tie in the script and not in SUT-R.
# DEV-97. The float rows whose value depends, by the formulas, on a number that PineTS rounds when it returns or stores it. PineTS keeps
# ta.atr and ta.rma to 1e-10, which is above 1e-9 of the value once the ATR is below 0.1. A closed list of row ids: a row that is not here
# has no such path, whatever its difference looks like. Being here gives a row nothing by itself.
STORED = {"calS": "float", "dsUp": "int", "dsDn": "int"}
STORED.update({i: "float" for i in (
    "dUp dDn d17Up d17Dn dIncUp dIncDn dolTDAtr dolPvDAtr cPDAtr cMDAtr lvr pPriorUp pPriorDn pS10Up pS10Dn pCUp pCDn pDispUp pDispDn "
    "rivP dolTPPrior dolPvPPrior cPPPrior cMPPrior etaStarUp etaStarDn r96.etaStarUp r96.etaStarDn q10H q50H q90H band.q10 band.q90 mHg "
    "calV calDeff oeShift1 oeShift2 oeShift3 oeShift4 oeShift5 oeShift6 oeShift7 atr14 r96.atr14 atr100 atr200 r96.atr200 atrE r96.atrE uBl "
    "rangeQ10 rangeQ90 emH").split()})
STORED_ETA = {"calS": ("etaStarUp", "etaStarDn"), "dsUp": ("etaStarUp",), "dsDn": ("etaStarDn",)}


def stored_setup(P: Side, R: Side, candles: Optional[list], scenario: Optional[dict], r15=None):
    """DEV-93 and DEV-97, register R-15 on the rows of STORED. Returns f(row id, field, i, j, pv) -> bool. On the first difference
    SUT-R runs once more with PineTS's rounding wherever the script stores a number (tools/pinets_store.stored_run). True only
    when SUT-P's value is that run's value under §1.2's tolerance (a Draw Score: the same integer), that run holds the same probes on
    every bar, and, for calS and the Draw Score, eta* passes on the bar or is itself R-15. A diagnostic: nothing else reads it."""
    if not candles or P.kind not in ("pinets", "stress:pinets") or scenario is None:
        return None
    memo: list = []

    def run() -> Optional[Side]:
        import pinets_store as ps                                                  # r15_setup put tools/ on the path
        if str(P.meta.get("pinets")) not in ps.VERSIONS or len(candles) != P.n + int(P.meta.get("skip") or 0) or R.n != P.n:
            return None
        _sutr()
        try:
            with ps.stored_run():
                S = sutr_side(candles, scenario)
        except ValueError:                                                         # a bar without prices: no emulation, no rule
            return None
        keep = all(same("float", x, y) for f in ("calN", "calK") for x, y in zip(S.rec(f) or [None], R.rec(f) or []))
        return S if keep and S.n == R.n else None

    def equal(row: str, field: str, i: int, j: int, pv: Any) -> bool:
        if not memo:
            memo.append(run())
        v = memo[0].rec(field) if memo[0] is not None else None
        return v is not None and same(STORED[row], pv, v[j])

    def eta_ok(f: str, i: int, j: int) -> bool:
        p, r = P.plot("t5 " + f), R.rec(f)
        return p is not None and r is not None and (same("float", p[i], r[j]) or bool(r15 and r15(f, i, j, p[i], r[j])) or equal(f, f, i, j, p[i]))

    def test(row: str, field: str, i: int, j: int, pv: Any) -> bool:
        return all(eta_ok(f, i, j) for f in STORED_ETA.get(row, ())) and equal(row, field, i, j, pv)
    return test


# DEV-98. In the DEV-97 list a float row is one whose value depends on a number that PineTS rounds. Every other row (targets and their
# prices, states, alerts, gate bits, K4, integers, sets, keys, whole steps) is limited: the storage half explains it only from FLAT on.
FLAT_ATR = 1e-7                                            # ATR14 below it: the 1e-10 storage grid is at least 0.1 % of the ATR


def limited(e: dict) -> bool:
    return STORED.get(e["id"]) != "float"


def _store():
    _sutr()                                                    # the emulation patches SUT-R's modules
    q = os.path.normpath(os.path.join(P6, "tools"))
    if q not in sys.path:
        sys.path.insert(0, q)
    import pinets_store
    return pinets_store


class Both:
    """DEV-98: the whole-run re-run of SUT-R with both named engine differences, PineTS's comparison (R-72) and its storage (R-15), M09's
    four places included. `on(j)` says whether bar j is at or after the run's first bar with 0 <= ATR14 < FLAT_ATR."""

    def __init__(self, P: Side, R: Side, candles: Optional[list], scenario: Optional[dict], side: Optional[Side] = None):
        a = R.rec("atr14") or []
        self.flat = next((j for j, v in enumerate(a) if nv(v) is not None and 0 <= v < FLAT_ATR), None)
        self.why, self._side, self._args = "", side, (P, R, candles, scenario)

    def on(self, j: int) -> bool:
        return self.flat is not None and j >= self.flat

    def side(self) -> Optional[Side]:
        if self._side is None and not self.why:
            ps = _store()
            P, R, candles, sc = self._args
            if P.kind not in ("pinets", "stress:pinets") or str(P.meta.get("pinets")) not in ps.VERSIONS:
                self.why = "SUT-P is not a run of a PineTS version whose source was read"
            elif not candles or sc is None or len(candles) != P.n + int(P.meta.get("skip") or 0) or R.n != P.n:
                self.why = "the bars or the scenario of the run are not known"
            else:
                try:
                    with ps.engine_run():
                        self._side = sutr_side(candles, sc, raw=True)
                except ValueError as e:                                            # a bar without prices: no emulation, no rule
                    self.why = str(e)
        return self._side


def runs_of(rows: List[list]) -> List[list]:
    """[[bar, p, r], ...] -> [[first, last, p, r], ...]: neighbouring bars with the same two values are one line, no bar is left out."""
    out: List[list] = []
    for b, p, r in rows:
        if out and out[-1][1] == b - 1 and out[-1][2:] == [p, r]:
            out[-1][1] = b
        else:
            out.append([b, b, p, r])
    return out


def _has(v: Any) -> bool:
    """A value that can show a difference: not na, not an empty set, not 0 (codes before they become names)."""
    return nv(v) is not None and v != () and v != 0


def to_names(col: list, table: dict, side: str) -> list:
    """Codes -> the names ARCH gives them, by that side's own table; a code without a name equals nothing on the other side."""
    return [None if nv(v) is None else table.get(str(int(v)) if nv(v) == int(v) else "", f"{side}: code {v} has no name") for v in col]


def _series_row(P: Side, R: Side, e: dict, tf: Any, pairs, raw: Optional[Side], res: Residuals, tmap: dict, r15=None, stored=None, both: Optional[Both] = None) -> dict:
    out = {"id": e["id"], "module": e["module"], "kind": e["kind"], "p": e.get("p"), "r": e.get("r"),
           "p_fixed": bool(e.get("p_fixed", False)), "vp_c3": bool(e.get("vp_c3", False))}
    if e.get("overlay"):
        out["overlay"] = e["overlay"]
    for k in ("probe", "hold", "mask", "digits"):
        if e.get(k):
            out[k] = e[k]
    if e.get("p_slots"):
        out["p"] = f"{e['p_slots']['t']} (k < {e['p_slots']['k']}), {e['p_slots']['n']}"
    if not e.get("r"):
        return dict(out, status="no SUT-R field", verdict=NOT_RUN, note=e.get("note", ""))
    rv, miss = r_column(R, e, tmap)
    rv = _apply(rv, tf, "R")
    if rv is None:
        if e.get("hold"):
            return dict(out, status=HOLD_PENDING, verdict=NOT_RUN, missing_sutr=miss,
                        note="ARCH §20.2 R-148 / DEV-73: the SUT-R run carries no " + ", ".join(miss))
        return dict(out, status="title-map miss (SUT-R)", verdict=NOT_RUN, missing_sutr=miss,
                    note=f"SUT-R run has no field or plot {', '.join(repr(x) for x in miss)}")
    if not e.get("p") and not e.get("p_slots"):
        return dict(out, status="no SUT-P title", verdict=NOT_RUN, note=e.get("note", "") or
                    "no SUT-P plot title fixed for this output (R-73: probe titles come from contracts/apex.json, S20)")
    pv, pmiss = p_column(P, e)
    pv = _apply(pv, tf)
    if pv is None:
        return dict(out, status="title-map miss (SUT-P)", verdict=NOT_RUN, missing_sutp=pmiss,
                    note="SUT-P run has no plot titled " + ", ".join(repr(t) for t in pmiss[:4]) +
                         (f" and {len(pmiss) - 4} more" if len(pmiss) > 4 else ""))
    kind, pv0, rv0 = e["kind"], pv, rv
    if e.get("codes"):                                      # ARCH names the states, each side has its own numbers
        t = tmap["code_names"][e["codes"]]
        pv, rv, kind, out["codes"] = to_names(pv, t["p"], "SUT-P"), to_names(rv, t["r"], "SUT-R"), "state", e["codes"]
    if e.get("p_fn") == "digit_sum":                        # a pack of two counts whose total SUT-R exports
        out["p_fn"] = f"sum of the two counts packed at {e['p_base']}"
        pv = [None if nv(v) is None else int(v) % e["p_base"] + int(v) // e["p_base"] for v in pv]
    if e.get("mask") == "pvLive":
        pv, out["ended_bars"] = pv_live(P, pv, rv, pairs)
    stale = set()
    if e.get("valid_in"):
        # R-158 (a): the output is the level while its own side's state makes it valid, else na. SUT-P's field is read through
        # SUT-P's state. SUT-R exports the output itself, so a level of SUT-R outside SUT-R's state is a difference.
        v = e["valid_in"]
        ps, rs = P.plot(v["p"]), R.rec(v["r"])
        if ps is None or rs is None:
            return dict(out, status="title-map miss (SUT-P)" if ps is None else "title-map miss (SUT-R)", verdict=NOT_RUN, note="its state column is missing")
        out["valid_in"], out["ndiff_raw"] = v, sum(not same(kind, pv[i], rv[j]) for _, i, j in pairs)
        pv = [x if nv(t) == v["state"] else None for x, t in zip(pv, ps)]
        stale = {j for _, _, j in pairs if nv(rv[j]) is not None and nv(rs[j]) != v["state"]}
    diffs = [(b, i, j) for b, i, j in pairs if j in stale or not same(kind, pv[i], rv[j])]
    names = lambda v: to_names(v, tmap["code_names"][e["codes"]]["r"], "SUT-R") if v is not None and e.get("codes") else v      # noqa: E731
    again = lambda side: names(_apply(r_column(side, e, tmap)[0], tf, "R")) if side is not None else None      # noqa: E731
    lim, memo98 = limited(e), []
    rawv = again(raw) if (raw is not None and diffs and lim) else None      # DEV-51, for the limited rows only (DEV-98)

    def both_eq(i: int, j: int) -> bool:
        if not memo98:
            memo98.append(again(both.side()))
        return memo98[0] is not None and j not in stale and same(kind, pv[i], memo98[0][j])

    counts: Counter = Counter()
    sample, shown, half = [], [], 0
    for b, i, j in diffs:
        on = both is not None and both.on(j)
        c = C9 if (rawv is not None and not on and j not in stale and same(kind, pv[i], rawv[j])) else (res.cls(e["id"], b) or "unclassified")
        if c == "unclassified" and r15 and e["r"] in ETA_SIDE and r15(e["r"], i, j, pv[i], rv[j]):
            c = "c:R-15"
        if c == "unclassified" and stored and e["id"] in STORED and stored(e["id"], e["r"], i, j, pv[i]):
            c = "c:R-15"
        if c == "unclassified" and both is not None and both_eq(i, j):
            if on or not lim:
                c = C98
                if lim:
                    shown.append([b, jsonable(pv[i]), jsonable(rv[j])])
            else:
                half += 1                                   # DEV-98: it would need the storage half before FLAT: stays FAIL, for a ruling
        counts[c] += 1
        if len(sample) < SAMPLE:
            sample.append([b, jsonable(pv[i]), jsonable(rv[j]), c])
    if kind in ("float", "int") and diffs:
        gap = [(abs(pv[i] - rv[j]), abs(pv[i] - rv[j]) / max(abs(rv[j]), 1e-300)) for _, i, j in diffs
               if all(isinstance(nv(x), (int, float)) for x in (pv[i], rv[j]))]
        out["max_abs_diff"], out["max_rel_diff"] = (max(g[k] for g in gap) if gap else None for k in (0, 1))      # raw, whatever its class
    n = len(pairs)
    out.update(status="compared", n=n, agree=n - len(diffs), share=(n - len(diffs)) / n if n else None,
               first=diffs[0][0] if diffs else None, last=diffs[-1][0] if diffs else None, ndiff=len(diffs),
               classes=dict(counts), cls=class_summary(dict(counts)), sample=sample,
               raw_checked=rawv is not None, n_value=sum(_has(pv0[i]) or _has(rv0[j]) for _, i, j in pairs))
    if shown:
        out["explained"] = runs_of(shown)                  # every bar with both values, never only a count
    if half:
        out["storage_half_needed"] = half
    part = [pv[i].n - len(pv[i].members) for _, i, _ in pairs if isinstance(pv[i], Partly)]
    if part:
        out["partly_recorded"] = {"bars": len(part), "uncompared_members": sum(part)}
    out["verdict"] = (P98 if counts.get(C98) else P15 if counts.get("c:R-15") else PASS if out["n_value"] or diffs else NEX) if (n and only_c(counts)) else (FAIL if n else NOT_RUN)
    if not n:
        out["note"] = "no compared bar"
    return out


def unmapped_plots(P: Side, tmap: dict) -> List[str]:
    used = map_titles(tmap)
    return sorted(t for t in P.plots if t not in used)


# =====================================================================================================================
# 6. Alerts
# =====================================================================================================================
# 6a. The mechanical R-14 rule (OT §5 R-14). PineTS 0.13.1, src/namespaces/Str.ts tostring(x, "mintick"):
#         decimals = max(0, -floor(log10(mintick || 0.01))), pattern "0." + "0" * decimals, mode halfUp
#     and numberFormat.ts roundDecimal, halfUp: on the shortest decimal digits of abs(x), a tie away from zero; the sign
#     goes when every printed digit is 0. SUT-R prints the tick's own decimals (R-51), so at mintick 0.25 the two texts of
#     20005.25 are "20005.3" and "20005.25". The rule rewrites SUT-R's price fields only.
def r14_decimals(mintick: float) -> int:
    return max(0, -math.floor(math.log10(mintick or 0.01)))


def _r14_round(x: Decimal, decimals: int) -> Decimal:
    return abs(x).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


@functools.lru_cache(maxsize=None)
def r14_one_to_one(mintick: float, decimals: int) -> bool:
    """No two prices on the tick grid print alike. Rounding commutes with a shift by a whole number, and the grid meets
    one after `den` ticks, so the ticks 0 ... den cover every pair of neighbours."""
    t = Decimal(repr(float(mintick)))
    got = [_r14_round(t * k, decimals) for k in range(t.as_integer_ratio()[1] + 1)]
    return all(a < b for a, b in zip(got, got[1:]))


def r14_setup(P: Side, R: Side) -> Tuple[Optional[Tuple[float, int]], str]:
    """((mintick, decimals), "") when the rule may be used on this pair of runs, else (None, why not)."""
    def tick(side: Side, col: Optional[list]) -> Optional[float]:
        v = {nv(x) for x in col or []} - {None}
        m = nv(side.meta.get("mintick"))
        v |= set() if m is None else {m}
        return float(v.pop()) if len(v) == 1 else None

    if P.kind not in ("pinets", "stress:pinets") or P.meta.get("pinets") != R14_PINETS:
        return None, f"SUT-P is not a run of PineTS {R14_PINETS}"
    tp, tr = tick(P, P.plot("t5 mintick")), tick(R, R.rec("mintick"))
    if tp is None or tr is None or tp <= 0 or tr <= 0:
        return None, f"no single mintick known for {'SUT-P' if tp is None or tp <= 0 else 'SUT-R'}"
    d = r14_decimals(tp)
    if not r14_one_to_one(tr, d):
        return None, f"{d} decimals are not one-to-one on the {tr:g} grid"
    if tp != tr:
        return None, f"the runs have different ticks ({tp:g}, {tr:g})"
    return (tr, d), ""


_PX = r"(−?\d+(?:\.\d+)?)"
_PX_FIELD = (re.compile(rf"(?:BSL|SSL) {_PX}"), re.compile(rf"{_PX}–{_PX}"))      # R-122: classes 7a, 8-12; class 15


def r14_message(message: str, prices: Any, mintick: float, decimals: int) -> Tuple[Optional[str], str]:
    """SUT-R's alert text as PineTS would print its prices, or (None, why not). `prices` is the twin's own record of the
    unrounded prices of each line. The price field is the third " · " field of a line; nothing else is touched."""
    lines = message.split("\n")
    if not isinstance(prices, (list, tuple)) or len(prices) != len(lines):
        return None, "SUT-R exports no prices for the line"
    out = []
    for line, px in zip(lines, prices):
        if not px:                                          # classes 13 and 14 print no price
            out.append(line)
            continue
        f = line.split(" · ")
        m = next((m for rx in _PX_FIELD for m in [rx.fullmatch(f[2]) if len(f) > 2 else None] if m), None)
        if m is None or len(m.groups()) != len(px) or any(nv(x) is None for x in px):
            return None, "no price field"
        s, pos = "", 0
        for k, x in enumerate(px, 1):
            v = Decimal(repr(float(x)))
            if v % Decimal(repr(float(mintick))) != 0:
                return None, "a price off the tick grid"
            if Decimal(m.group(k).replace("−", "-")) != v:
                return None, "the printed price is not the recorded one"
            q = _r14_round(v, decimals)
            s += f[2][pos:m.start(k)] + ("−" if v < 0 and q != 0 else "") + f"{q:f}"
            pos = m.end(k)
        f[2] = s + f[2][pos:]
        out.append(" · ".join(f))
    return "\n".join(out), ""


def _r14_match(R: Side, bar_of: Dict[int, int], keyed: bool, p_only: Counter, r_only: Counter,
               rule: Tuple[float, int]) -> Tuple[Counter, Counter, Counter]:
    """(SUT-P tuples, SUT-R tuples, refusals) of the pairs that are equal once the rule rewrote SUT-R's prices. Only
    what the exact comparison left over takes part, and each alert is used once."""
    left_p, left_r = Counter(p_only), Counter(r_only)
    hit_p: Counter = Counter()
    hit_r: Counter = Counter()
    refused: Counter = Counter()
    for a in R.alerts or []:
        t = _alert_tuple(a, bar_of, keyed)
        if t is None or left_r[t] <= 0:
            continue
        left_r[t] -= 1
        if not any(a.get("prices") or []):
            refused["no price in the text" if a.get("prices") is not None else "SUT-R exports no prices for the line"] += 1
            continue
        msg, why = r14_message(t[1], a.get("prices"), *rule)
        if msg is None:
            refused[why] += 1
            continue
        u = (t[0], msg) + t[2:]
        if left_p[u] > 0:
            left_p[u] -= 1
            hit_p[u] += 1
            hit_r[t] += 1
    return hit_p, hit_r, refused


def _alert_tuple(a: dict, bar_of: Dict[int, int], keyed: bool) -> Optional[tuple]:
    b = bar_of.get(int(a["bar"]))
    if b is None:
        return None
    t = (b, str(a.get("message") or ""))
    return t + (nv(a.get("classes")), nv(a.get("keys"))) if keyed else t


def _alert_tuples(side: Side, bar_of: Dict[int, int], keyed: bool) -> Counter:
    c: Counter = Counter()
    for a in side.alerts or []:
        t = _alert_tuple(a, bar_of, keyed)
        if t is not None:
            c[t] += 1
    return c


def _alert_tuples_r14(side: Side, bar_of: Dict[int, int], keyed: bool, rule: Optional[Tuple[float, int]]) -> Counter:
    """A re-run's alerts as PineTS prints them (DEV-103): a line with prices takes the R-14 form, every other line stays."""
    c: Counter = Counter()
    for a in side.alerts or []:
        t = _alert_tuple(a, bar_of, keyed)
        if t is not None:
            msg = r14_message(t[1], a.get("prices"), *rule)[0] if rule is not None and any(a.get("prices") or []) else None
            c[t if msg is None else (t[0], msg) + t[2:]] += 1
    return c


def compare_alerts(P: Side, R: Side, pairs, *, raw: Optional[Side] = None, res: Optional[Residuals] = None, both: Optional[Both] = None) -> dict:
    """§1.2 alerts: identical multisets of (bar, message), with (class, side, key) when both sides export them. Two
    counts: `n_common` as printed, `n_equal_r14` with the pairs that the mechanical R-14 rule makes equal. When only those
    pairs differ the verdict is "PASS under R-14", never PASS."""
    res = res or Residuals()
    if P.alerts is None or R.alerts is None:
        return {"status": "not exported", "verdict": NOT_RUN}
    keyed = all("keys" in a for a in P.alerts) and all("keys" in a for a in R.alerts) and bool(P.alerts or R.alerts)
    pb = {i: b for b, i, _ in pairs}
    rb = {j: b for b, _, j in pairs}
    cp, cr = _alert_tuples(P, pb, keyed), _alert_tuples(R, rb, keyed)
    p_only, r_only = cp - cr, cr - cp
    n_common, n_po, n_ro = sum((cp & cr).values()), sum(p_only.values()), sum(r_only.values())
    rule, why = r14_setup(P, R)
    r14: Dict[str, Any] = {"applied": rule is not None, "why_not": why, "n": 0, "refused": {}}
    if rule is not None:
        r14.update(mintick=rule[0], decimals=rule[1])
        hp, hr, refused = _r14_match(R, rb, keyed, p_only, r_only, rule)
        p_only, r_only = p_only - hp, r_only - hr
        r14.update(n=sum(hp.values()), refused=dict(refused))
    craw = _alert_tuples(raw, rb, keyed) if (raw is not None and raw.alerts is not None and (p_only or r_only)) else None
    flat = {b for b, _, j in pairs if both is not None and both.on(j)}
    b98 = both.side() if flat and any(t[0] in flat for ms in (p_only, r_only) for t in ms) else None
    c98 = _alert_tuples(b98, rb, keyed) if b98 is not None and b98.alerts is not None else None
    praw, p98 = (None if x is None else _alert_tuples_r14(y, rb, keyed, rule) for x, y in ((craw, raw), (c98, b98)))      # SUT-P's own print
    counts: Counter = Counter()
    samples: Dict[str, list] = {"p_only": [], "r_only": []}
    bars, shown = [], []
    for which, ms in (("p_only", p_only), ("r_only", r_only)):
        for t, k in sorted(ms.items()):
            alt, name = (c98, C98) if t[0] in flat else (craw, C9)
            prt = p98 if t[0] in flat else praw
            if alt is not None and ((which == "p_only" and max(alt[t], prt[t]) >= cp[t]) or (which == "r_only" and alt[t] <= cp[t])):
                c = name
                if c == C98:
                    shown.append([t[0], t[0]] + ([t[1], None] if which == "p_only" else [None, t[1]]))
            else:
                c = res.cls("alerts", t[0]) or "unclassified"
            counts[c] += k
            bars.append(t[0])
            if len(samples[which]) < SAMPLE:
                samples[which].append([t[0], t[1][:160], c] + ([jsonable(t[2]), jsonable(t[3])] if keyed else []))
    n = max(sum(cp.values()), sum(cr.values()))
    return {"status": "compared", "keyed": keyed, "n_p": sum(cp.values()), "n_r": sum(cr.values()), "n_common": n_common,
            "share": n_common / n if n else 1.0, "n_p_only": n_po, "n_r_only": n_ro, "r14": r14,
            "n_equal_r14": n_common + r14["n"], "n_p_only_r14": sum(p_only.values()), "n_r_only_r14": sum(r_only.values()),
            "first": min(bars) if bars else None, "last": max(bars) if bars else None, "classes": dict(counts),
            "cls": class_summary(dict(counts)), "sample": samples, **({"explained": shown} if shown else {}),
            "verdict": FAIL if not only_c(counts) else P14 if r14["n"] else P98 if shown else PASS if n else NEX,
            "note": "tuple (bar, message)" + (" + (classes, keys)" if keyed else
                                              "; class/side/key compared through the M24 alertMask / alertKey series")}


# =====================================================================================================================
# 7. Drawings
# =====================================================================================================================
def _yloc(v: Any) -> str:
    s = str(v or "price").lower().replace("yloc.", "")
    if s.startswith("pr"):
        return "price"
    if s.startswith("ab") or s == "abovebar":
        return "abovebar"
    if s.startswith("be") or s.startswith("bl") or s == "belowbar":
        return "belowbar"
    return s


def _x(v: Any, xloc: Any, tmap_: Optional[Dict[int, int]]) -> Any:
    v = nv(v)
    if v is None:
        return None
    if str(xloc or "").lower() in ("bt", "bar_time", "xloc.bar_time") and tmap_ is not None:
        return tmap_.get(int(v), ("time", int(v)))
    return int(v)


def norm_drawings(dr: Optional[dict], *, times: Optional[Sequence[int]], roles_in: Optional[Iterable[str]],
                  text_chars: int = 80) -> Tuple[List[tuple], List[tuple], int]:
    """(kept, excluded-by-role, hidden-dropped) object tuples. DEV-51: hidden fixed-pool objects (na coordinates) are
    dropped; labels above / below the bar compare on (x, yloc, text). Objects without a role (SUT-P) are all kept."""
    roles_in = set(roles_in) if roles_in is not None else None
    tix = {int(t): i for i, t in enumerate(times)} if times is not None else None
    kept, excl, hidden = [], [], 0
    dr = dr or {}

    def put(o: dict, t: tuple) -> None:
        role = o.get("role")
        if role is not None and roles_in is not None and role not in roles_in:
            excl.append(t)
        else:
            kept.append(t)

    for o in dr.get("lines") or []:
        t = ("line", _x(o.get("x1"), o.get("xloc"), tix), nv(o.get("y1")), _x(o.get("x2"), o.get("xloc"), tix), nv(o.get("y2")))
        if None in t:
            hidden += 1
            continue
        put(o, t)
    for o in dr.get("boxes") or []:
        t = ("box", _x(o.get("left"), o.get("xloc"), tix), nv(o.get("top")), _x(o.get("right"), o.get("xloc"), tix),
             nv(o.get("bottom")))
        if None in t:
            hidden += 1
            continue
        put(o, t)
    for o in dr.get("labels") or []:
        yl = _yloc(o.get("yloc"))
        x = _x(o.get("x"), o.get("xloc"), tix)
        text = str(o.get("text") or "")[:text_chars]
        y = nv(o.get("y")) if yl == "price" else None
        if x is None or (yl == "price" and y is None):
            hidden += 1
            continue
        put(o, ("label", x, yl, y, text))
    for o in dr.get("polylines") or []:
        pts = tuple((_x(p.get("index"), "bi", tix), nv(p.get("price"))) for p in (o.get("points") or []))
        if not pts or all(p[1] is None for p in pts):
            hidden += 1
            continue
        # R-164: a point between two neighbours of the same price draws nothing (the path may be H + 1 points or its two ends)
        pts = tuple(p for i, p in enumerate(pts) if not (0 < i < len(pts) - 1 and None not in (p[1], pts[i - 1][1], pts[i + 1][1])
                    and pts[i - 1][1] == p[1] == pts[i + 1][1] and None not in (pts[i - 1][0], p[0], pts[i + 1][0]) and pts[i - 1][0] < p[0] < pts[i + 1][0]))
        put(o, ("polyline", pts))
    return kept, excl, hidden


def _obj_same(a: Any, b: Any) -> bool:
    if isinstance(a, tuple) and isinstance(b, tuple):
        return len(a) == len(b) and all(_obj_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return same("float", a, b)
    return a == b


def _match(A: List[tuple], B: List[tuple]) -> Tuple[List[tuple], List[tuple]]:
    """Greedy set matching with the float tolerance; returns (A-only, B-only)."""
    left = list(B)
    a_only = []
    for a in A:
        for k, b in enumerate(left):
            if _obj_same(a, b):
                del left[k]
                break
        else:
            a_only.append(a)
    return a_only, left


def strict_object(o: tuple) -> bool:
    """DEV-101: an object that only a layer of the DOL-only list can draw: every polyline (path, cone) and every label that
    names the DOL, the other side or the path's end. With extra layers on, a line, box or other label of SUT-P alone may be theirs."""
    return o[0] == "polyline" or (o[0] == "label" and any(w in o[4] for w in ("DOL", "other side", "scenario", "% range")))


def compare_drawings(P: Side, R: Side, tmap: dict, *, raw: Optional[Side] = None,
                     res: Optional[Residuals] = None, name: str = C9) -> dict:
    """`raw`: the re-run that may explain a difference, `name` its class (C98 when the run is flat before its last bar, DEV-98)."""
    res = res or Residuals()
    if P.drawings is None or R.drawings is None:
        return {"status": "not exported", "verdict": NOT_RUN}
    cfg = tmap.get("drawings", {})
    roles = cfg.get("roles_in")
    nch = int(cfg.get("label_text_chars", 80))
    pk, _, ph = norm_drawings(P.drawings, times=P.times, roles_in=roles, text_chars=nch)
    rk, rx, rh = norm_drawings(R.drawings, times=R.times, roles_in=roles, text_chars=nch)
    p_only, r_only = _match(pk, rk)
    p_only, _ = _match(p_only, rx)                     # SUT-P objects that equal an out-of-list SUT-R object
    n_match, extra = len(pk) - len(p_only), Counter()
    if cfg.get("extra_layers"):                        # DEV-101: SUT-P also draws layers that are not in the DOL-only list
        extra = Counter(o[0] for o in p_only if not strict_object(o))
        p_only = [o for o in p_only if strict_object(o)]
    rawk = None
    if raw is not None and raw.drawings is not None and (p_only or r_only):
        rawk, _, _ = norm_drawings(raw.drawings, times=raw.times, roles_in=roles, text_chars=nch)
    counts: Counter = Counter()
    shown: List[list] = []
    sample: Dict[str, list] = {"p_only": [], "r_only": []}
    for which, objs in (("p_only", p_only), ("r_only", r_only)):
        for o in objs:
            c = None
            if rawk is not None:
                hit = not _match([o], rawk)[0]
                c = name if (hit if which == "p_only" else not hit) else None
                if c == C98:
                    shown.append([None, None] + ([jsonable(o), None] if which == "p_only" else [None, jsonable(o)]))
            c = c or res.cls("drawings", o[1] if isinstance(o[1], int) else -1) or "unclassified"
            counts[c] += 1
            if len(sample[which]) < SAMPLE:
                sample[which].append([jsonable(o)[:6] if o[0] == "polyline" else jsonable(o), c])
    n = max(len(pk), len(rk))
    by_type = {t: {"p": sum(1 for o in pk if o[0] == t), "r": sum(1 for o in rk if o[0] == t)}
               for t in ("line", "box", "label", "polyline")}
    return {"status": "compared", "n_p": len(pk), "n_r": len(rk), "n_matched": n_match, "share": n_match / n if n else 1.0,
            "n_p_only": len(p_only), "n_r_only": len(r_only), "hidden_dropped": {"p": ph, "r": rh},
            "r_out_of_list": len(rx), "by_type": by_type, "classes": dict(counts), "cls": class_summary(dict(counts)),
            "sample": sample, **({"extra_layers_not_compared": dict(extra)} if cfg.get("extra_layers") else {}), "verdict": FAIL if not only_c(counts) else P98 if shown else PASS if n else NEX, **({"explained": shown} if shown else {}),
            "label_text_chars": nch,
            "note": ("one way (DEV-101): every SUT-R object must be there; SUT-P's other lines, boxes and labels are counted, not judged; " if cfg.get("extra_layers") else "")
                    + "DOL-only list (DEV-56) on SUT-R roles " + ", ".join(roles or []) + "; DEV-51 hidden/label rules; "
                    f"label text compared on its first {nch} characters (run_stress.mjs export limit)"}


# =====================================================================================================================
# 8. VP-R7 (HTF reads)
# =====================================================================================================================
def new_from_time1(new: Sequence[Any], t1: Sequence[Any]) -> List[int]:
    """Bars where the new-period flag disagrees with "the request's own time[1] changed" (ARCH §15 rule 3: bar 0 and an
    na neighbour are never new)."""
    bad = []
    for i in range(len(new)):
        a, b = nv(t1[i]), nv(t1[i - 1]) if i else None
        want = int(a is not None and b is not None and a != b)
        got = nv(new[i])
        if (got or 0) != want:
            bad.append(i)
    return bad


def compare_vp_r7(P: Side, R: Side, tmap: dict, pairs, *, raw: Optional[Side] = None,
                  res: Optional[Residuals] = None) -> dict:
    """R1-R6 values against SUT-R's [1]-shifted M13 aggregation (sutr_htf.series_m13), D checks counted on the bars
    where SUT-R's D request starts a new period; new-period flags checked against time[1] on each side."""
    res = res or Residuals()
    cfg = tmap.get("vp_r7", {})
    need = int(cfg.get("min_d_checks", 275))
    if not R.htf:
        return {"status": "no SUT-R M13 series (needs the in-process SUT-R run)", "verdict": NOT_RUN, "min_d_checks": need}
    rows, internal = [], {}
    byid = {e["id"]: e for e in cfg.get("series", [])}
    val = lambda e, pv, rv: sum(_has(pv[i]) or _has(rv[j]) for _, i, j in pairs)                                # noqa: E731
    for e in cfg.get("series", []):
        if na_row(e):
            rows.append(na_row(e))
            continue
        rv = R.htf.get(e["r"])
        row = {"id": e["id"], "kind": e["kind"], "r": e["r"], "p": e.get("p")}
        if rv is None:
            rows.append(dict(row, status="title-map miss (SUT-R)" if e["r"] else "no SUT-R field", verdict=NOT_RUN))
            continue
        if e.get("new_from") and e["new_from"] in byid:
            t1 = R.htf.get(byid[e["new_from"]]["r"])
            if t1 is not None:
                internal[e["id"]] = len(new_from_time1(rv, t1))
        pv = P.plot(e.get("p")) if e.get("p") else None
        if pv is None:
            rows.append(dict(row, status="no SUT-P title" if not e.get("p") else "title-map miss (SUT-P)", verdict=NOT_RUN))
            continue
        diffs = [(b, i, j) for b, i, j in pairs if not same(e["kind"], pv[i], rv[j])]
        rawv = raw.htf.get(e["r"]) if (raw is not None and diffs) else None
        counts: Counter = Counter()
        for b, i, j in diffs:
            c = C9 if (rawv is not None and same(e["kind"], pv[i], rawv[j])) else (res.cls(e["id"], b) or "unclassified")
            counts[c] += 1
        rows.append(dict(row, status="compared", n=len(pairs), n_value=val(e, pv, rv), ndiff=len(diffs), first=diffs[0][0] if diffs else None,
                         last=diffs[-1][0] if diffs else None, classes=dict(counts), cls=class_summary(dict(counts)),
                         verdict=FAIL if any(k != "c:R-1" for k in counts) else PASS if diffs or val(e, pv, rv) else NEX))   # VP-R7: named R-1 only
    dnew = R.htf.get("m13_pdNew")
    n_d = sum(1 for b, _, j in pairs if dnew is not None and (nv(dnew[j]) or 0) == 1)
    p_new_bad = {}
    for e in cfg.get("series", []):
        if e.get("new_from") and e.get("p") and byid.get(e["new_from"], {}).get("p"):
            pn, pt = P.plot(e["p"]), P.plot(byid[e["new_from"]]["p"])
            if pn is not None and pt is not None:
                p_new_bad[e["id"]] = len(new_from_time1(pn, pt))
    compared = [r for r in rows if r["status"] == "compared"]
    if any(r["verdict"] == FAIL for r in compared) or any(internal.values()) or any(p_new_bad.values()):
        verdict = FAIL
    elif len(compared) < sum(r["verdict"] != NAP for r in rows):
        verdict = NOT_RUN
    elif n_d < need:
        verdict = INCOMPLETE
    else:
        verdict = PASS
    return {"status": "compared" if compared else "SUT-R side only", "rows": rows, "d_checks": n_d, "min_d_checks": need,
            "d_checks_ok": n_d >= need, "sutr_new_vs_time1_violations": internal, "sutp_new_vs_time1_violations": p_new_bad,
            "n_compared_rows": len(compared), "n_rows": len(rows), "tally": tally(r["verdict"] for r in rows), "verdict": verdict,
            "note": "0 mismatches outside named R-1 cases (VP §3.2); a mismatch is passed only when named R-1 in --residuals"}


# =====================================================================================================================
# 9. One comparison
# =====================================================================================================================
def tally(verdicts: Iterable[str]) -> Dict[str, int]:
    """Rows per verdict, always with these six (R-157, DEV-92: shown next to each other)."""
    c = Counter(verdicts)
    return {k: c.pop(k, 0) for k in (PASS, FAIL, NOT_RUN, NEX, NAP, OOS)} | dict(c)                      # and P14, P15 where they occur


def r15_text(reports: Iterable[dict]) -> str:
    """DEV-95: every series that passed only with R-15: bars and largest raw difference over the pairs, absolute and relative."""
    out = []
    for v, cs in ((P15, ("c:R-15",)), (P98, (C98, "c:R-15"))):
        per: Dict[str, list] = {}
        for x in (x for r in reports for x in r.get("series") or [] if x["verdict"] == v):
            o = per.setdefault(x["id"], [0, 0.0, 0.0])
            o[:] = o[0] + sum(x["classes"].get(c, 0) for c in cs), max(o[1], x.get("max_abs_diff") or 0.0), max(o[2], x.get("max_rel_diff") or 0.0)
        if per:
            out.append(f"{v}: " + ", ".join(f"{i} ({n} bars, at most {d:.2g}, relative {q:.2g})" for i, (n, d, q) in per.items()))
    return ", ".join(out)


def explained(reports: Iterable[dict]) -> List[dict]:
    """DEV-98: every target, state, alert, gate bit, integer or drawing that only the re-run with both engine differences explains:
    {run, row, first, last, sutp, sutr}. On these bars the script under PineTS and the script on TradingView differ."""
    out = []
    for r in reports:
        for i, x in [(x["id"], x) for x in r.get("series") or []] + [(k, r.get(k) or {}) for k in ("alerts", "drawings")]:
            out += [{"run": r.get("dataset") or r.get("run"), "row": i, "first": a, "last": b, "sutp": p, "sutr": q} for a, b, p, q in x.get("explained") or []]
    return out


# rows that count or measure and name no target, state, alert or gate: RESULTS.md gives their bars, the parity report their values
COUNTS = frozenset("volPct sessIn nPool nReg nPark nRegions nWatch nFvg nIfvg shockAge nPending calN calK nBlk nH0 nH1 nH2 covN covIn covBelow covAbove covHat nHPack "
                   "covPack nsN nsUp nsDn ringN rN r67DecN slotMin nEffH calG fqs unit rankViol".split())


def explained_md(items: List[dict], full: bool = True) -> List[str]:
    if not items:
        return []
    more: Dict[Tuple[str, str], int] = {}
    for x in items if not full else []:
        if x["row"] in COUNTS:
            more[x["run"], x["row"]] = more.get((x["run"], x["row"]), 0) + x["last"] - x["first"] + 1
    items = [x for x in items if (x["run"], x["row"]) not in more]
    t = lambda v: "na" if v is None else str(v).replace("|", "/").replace("\n", " / ")[:160]                      # noqa: E731
    return ["", f"**Explained only by PineTS's own arithmetic, R-72 and R-15 together (DEV-98).** On these bars the script under PineTS and "
            "the script on TradingView differ. SUT-R's value is the one of TradingView's comparison rule; TradingView's own storage of the ATR was not tested.",
            "", "| run | row | bars | script under PineTS | SUT-R |", "|---|---|---|---|---|"] + \
           [f"| {x['run']} | {x['row']} | {'last bar' if x['first'] is None else x['first'] if x['first'] == x['last'] else str(x['first']) + '-' + str(x['last'])} | {t(x['sutp'])} | {t(x['sutr'])} |" for x in items] + \
           ([""] + [f"- {r}: counts, each value in the parity report: " + ", ".join(f"{i} {n} bars" for (q, i), n in more.items() if q == r) for r in dict.fromkeys(r for r, _ in more)] if more else [])


def tally_text(t: Dict[str, int]) -> str:
    return ", ".join(f"{n} {k}" for k, n in t.items() if n or k in (PASS, FAIL, NOT_RUN, NEX, NAP))


def unexercised(reports: Iterable[dict], of: str = "series") -> List[str]:
    """DEV-92: the rows of X-PAR ("series") or VP-R7 ("vp_r7") that agreed without a value on every pair that compared them.
    One pair with a value and an equal result takes a row off this list; a failed or missing row is judged elsewhere."""
    idle, seen = set(), set()
    for r in reports:
        for x in (r.get("series") or []) if of == "series" else ((r.get("vp_r7") or {}).get("rows") or []):
            (idle if x["verdict"] == NEX else seen if x["verdict"] in (PASS, *NAMED, FAIL) else set()).add(x["id"])
    return sorted(idle - seen)


ASSERT0 = ("invHits", "rankViol")                          # R-161 (c): counters whose only right value is 0


def counters_proven(control: Optional[dict], script_sha: str) -> Dict[str, str]:
    """DEV-93: {id: text} of the assertion counters that a planted fault made count on this very script (counter_controls.py)."""
    if not control or not script_sha or control.get("script_sha256") != script_sha:
        return {}
    c = control.get("counters") or {}
    return {i: f"{i} is 0 on every pair and counted {c[i]['planted']} with the fault \"{c[i]['fault']}\" (counter_controls.py)" for i in ASSERT0
            if i in c and c[i].get("unmodified") == 0 and (c[i].get("planted") or 0) > 0}


def no_plain_pass(v: str, idle: Sequence[str]) -> str:
    """A family with a row that no pair exercised is never a pass."""
    return INCOMPLETE if idle and v in (PASS, P14, NEX) else v


def idle_text(idle: Sequence[str]) -> str:
    return f"{len(idle)} row(s) NOT EXERCISED on any pair: {', '.join(idle)}" if idle else ""


def na_row(entry: dict) -> Optional[dict]:
    """The row of an entry marked not_applicable; None for any other entry."""
    if not entry.get("not_applicable"):
        return None
    if entry["id"] not in NOT_APPLICABLE:
        raise ParityError(f"the map marks {entry['id']!r} not applicable; only {', '.join(NOT_APPLICABLE)} may be (R-157)")
    return {"id": entry["id"], "module": entry.get("module", "M13"), "kind": entry["kind"], "p": None, "r": entry.get("r"),
            "status": "not applicable", "verdict": NAP, "reason": NOT_APPLICABLE[entry["id"]]}


def verdict_of(parts: Iterable[str]) -> str:
    parts = [p for p in parts if p not in (OOS, NAP)]
    if NEX in parts:                                       # neither for nor against; alone it is no pass
        parts = [p for p in parts if p != NEX]
        if not parts:
            return NEX
    if any(p == FAIL for p in parts):
        return FAIL
    parts = [PASS if p in NAMED else p for p in parts]       # a label of one series; the reports name it beside every family
    if parts and all(p in (PASS, P14) for p in parts):
        return P14 if P14 in parts else PASS
    return INCOMPLETE if any(p in (PASS, P14) for p in parts) else NOT_RUN


def add_probe2(P: Side, Q: Side) -> None:
    """DEV-89: take the "p2 " plots of Q, the run of the same input with the second probe, into P. Q must be the same run
    otherwise: same bars, and every other plot, alert and drawing that both carry identical (na = na, no tolerance)."""
    eq = lambda a, b: a is b or a == b or (nv(a) is None and nv(b) is None)                                  # noqa: E731
    both = [t for t in Q.plots if t in P.plots]
    bad = [t for t in both if not all(map(eq, P.plots[t], Q.plots[t]))] if P.n == Q.n and P.times == Q.times else ["bars"]
    bad += [k for k in ("skip", "pinets") if P.meta.get(k) != Q.meta.get(k)]
    bad += [k for k in ("alerts", "drawings") if None not in (getattr(P, k), getattr(Q, k)) and getattr(P, k) != getattr(Q, k)]
    extra = [t for t in Q.plots if t not in P.plots and not t.startswith(P2)]
    if bad or extra or not both or not any(t.startswith(P2) for t in Q.plots):
        raise ParityError(f"the second probe's run is not the same run as {P.label}: differs on {bad[:5]}, unknown plots {extra[:5]}, "
                          f"{len(both)} shared plot(s)")
    P.plots.update({t: c for t, c in Q.plots.items() if t.startswith(P2)})
    P.meta["probe2_shared_plots"] = len(both)


def compare_runs(P: Side, R: Side, tmap: dict, *, raw: Optional[Side] = None, raw_fn=None, res: Optional[Residuals] = None,
                 warmup: int = 0, label: str = "", dataset: Optional[str] = None, dry: bool = False,
                 contract: Optional[dict] = None, title_check: bool = True, candles: Optional[list] = None,
                 scenario: Optional[dict] = None, both: Optional[Side] = None) -> dict:
    """Compare two runs. `raw` (or `raw_fn()`, called only when residuals exist) is SUT-R re-run with RAW_COMPARE.
    `both` stands for DEV-98's re-run in tests; else it is made here from the candles and the scenario when a bar needs it.
    `contract` (contracts/apex.json) adds the title check: every contract title must be in the map and in the run.
    `title_check` False (the CLI's --contract none) says that the check was left out on request: never PASS."""
    res = res or Residuals()
    skips = P.meta.get("skip"), R.meta.get("skip")
    if None not in skips and skips[0] != skips[1]:
        raise ParityError(f"the runs start at different bars of the file (skip {skips[0]} vs {skips[1]}): not one input "
                          "(set \"skip\" in the scenario and give the whole file as --candles)")
    pairs = align(P, R, warmup)
    r15 = r15_setup(P, R, candles) if candles else None
    stored = stored_setup(P, R, candles, scenario, r15) if r15 else None
    b98 = Both(P, R, candles, scenario, both)
    rows = compare_series(P, R, tmap, pairs, res=res, r15=r15, stored=stored)
    ov = tmap.get("overlay") or {}
    alerts = compare_alerts(P, R, pairs, res=res) if ov.get("alerts", True) else {"status": "skipped by overlay", "verdict": NOT_RUN}
    draw = compare_drawings(P, R, tmap, res=res) if ov.get("drawings", True) else {"status": "skipped by overlay", "verdict": NOT_RUN}
    residual = any(r.get("ndiff") for r in rows) or alerts.get("n_p_only_r14") or alerts.get("n_r_only_r14") \
        or draw.get("n_p_only") or draw.get("n_r_only")
    if residual and raw is None and raw_fn is not None:
        raw = raw_fn()
    if residual:                                        # the re-runs: DEV-51 (comparisons only) and DEV-98 (comparisons and storage)
        rows = compare_series(P, R, tmap, pairs, raw=raw, res=res, r15=r15, stored=stored, both=b98)
        if alerts.get("status") == "compared":
            alerts = compare_alerts(P, R, pairs, raw=raw, res=res, both=b98)
        if draw.get("status") == "compared" and (draw.get("n_p_only") or draw.get("n_r_only")):
            end = bool(pairs) and b98.on(pairs[-1][2])
            draw = compare_drawings(P, R, tmap, raw=b98.side() if end else raw, res=res, name=C98 if end else C9)
    r7 = compare_vp_r7(P, R, tmap, pairs, raw=raw, res=res) if not ov else {"status": "skipped by overlay", "verdict": NOT_RUN}
    c9 = Counter()
    for r in rows:
        if r.get("classes", {}).get(C9):
            c9[r["module"]] += r["classes"][C9]
    if not pairs and P.n <= max(0, warmup):                 # DEV-92: the input ends inside the warm-up, so there is nothing to compare
        for r in rows + (r7.get("rows") or []):
            if r["status"] == "compared" and r["verdict"] in (NOT_RUN, PASS):
                r["verdict"] = NEX
        for d in (alerts, draw, r7):
            if d.get("status") == "compared" and d["verdict"] != FAIL:
                d["verdict"] = NEX
        if "tally" in r7:
            r7["tally"] = tally(r["verdict"] for r in r7["rows"])
    in_rows = [r for r in rows if r["verdict"] not in (OOS, NAP)]
    modules: Dict[str, dict] = {}
    for r in in_rows:
        if not r.get("vp_c3"):
            continue
        m = modules.setdefault(r["module"], {"outputs": [], "verdicts": []})
        m["outputs"].append(r["id"])
        m["verdicts"].append(r["verdict"])
    for m in modules.values():
        m["verdict"] = verdict_of(m["verdicts"])
        del m["verdicts"]
    xpar = verdict_of([r["verdict"] for r in in_rows] + [alerts["verdict"], draw["verdict"]])
    p_unmatched = max(0, P.n - max(0, warmup)) - len(pairs)      # SUT-P bars after warm-up with no SUT-R bar
    # SUT-R bars from the first compared one on that SUT-P does not have: a SUT-P run that stopped early or skipped bars
    r_gap = (R.n - pairs[0][2]) - len(pairs) if pairs else 0
    if (p_unmatched or r_gap) and xpar in (PASS, P14):
        xpar = INCOMPLETE                                  # §1.2 covers every bar after the warm-up, not a subset
    unmapped = unmapped_plots(P, tmap)
    c_unmapped, c_missing = [], []
    if contract is not None and not ov:
        ct, used = contract_titles(contract), map_titles(tmap)
        c_unmapped, c_missing = [t for t in ct if t not in used], [t for t in ct if t not in P.plots]
    blocked = []
    if unmapped:
        blocked.append(f"{len(unmapped)} SUT-P plot(s) with no map entry")
    if c_unmapped:
        blocked.append(f"{len(c_unmapped)} contract title(s) with no map entry")
    if c_missing:
        blocked.append(f"{len(c_missing)} contract title(s) the SUT-P run does not carry")
    if not title_check:
        blocked.append("the contract's title check was skipped (--contract none)")
    if blocked and xpar in (PASS, P14):
        xpar = INCOMPLETE                                  # §1.2: every exported series; an unnamed one is not compared
    return {"schema": SCHEMA, "label": DRY_LABEL if dry else "", "run": label, "dataset": dataset,
            "p": {"kind": P.kind, "n": P.n, **{k: v for k, v in P.meta.items() if v is not None}},
            "r": {"kind": R.kind, "n": R.n, **{k: v for k, v in R.meta.items() if v is not None}},
            "raw_rerun": raw is not None, "both_rerun": {"made": b98._side is not None, "flat_from": b98.flat, "why_not": b98.why}, "overlay": ov.get("name"), "warmup": warmup,
            "bars": {"compared": len(pairs), "first": pairs[0][0] if pairs else None, "last": pairs[-1][0] if pairs else None,
                     "p_unmatched": p_unmatched, "r_unmatched": max(0, R.n - len(pairs)), "r_missing_in_p": r_gap},
            "series": rows, "tally": tally(r["verdict"] for r in rows), "alerts": alerts, "drawings": draw, "vp_r7": r7, "unmapped_p_plots": unmapped,
            "contract_unmapped": c_unmapped, "contract_missing_in_run": c_missing, "pass_blocked_by": blocked,
            "c_nine_digit_per_module": dict(c9), "modules": modules, "x_par": xpar,
            "sutr_checks": sutr_self_checks(R)}


def sutr_self_checks(R: Side) -> dict:
    """SUT-R facts the comparison depends on (class (b) candidates, never silently passed)."""
    out = {}
    dq = R.rec("dqCode")
    if dq is not None:
        bad = [i for i, v in enumerate(dq) if nv(v) is not None and digit(v, 4, 2) not in (0, None)]
        out["dq_slot2_nonzero_bars"] = len(bad)
        if bad:
            out["dq_slot2_note"] = ("SUT-R packs a non-zero state at j = 2 (its 'costs' slot, sutr_types.DQ_SUBSYSTEMS); "
                                    "R-106 item 12 / DEV-57 put chart type there (0 offline): class (b) candidate (G4)")
    return out


# =====================================================================================================================
# 10. SUT-R in process (read-only import)
# =====================================================================================================================
def _sutr():
    sys.dont_write_bytecode = True
    if REF not in sys.path:
        sys.path.insert(0, REF)
    import sutr_engine  # noqa: E402
    return sutr_engine


def load_candles(path: str) -> list:
    rows = read_json(path)
    for r in rows:
        if r.get("volume") is None:
            r["volume"] = float("nan")
    return rows


def sutr_side(candles: list, scenario: Optional[dict], *, raw: bool = False, htf: bool = True, label: str = "SUT-R") -> Side:
    E = _sutr()
    sc = dict(scenario or {})
    if raw:
        sc.update(E.RAW_COMPARE)
    out = E.run(candles, sc)
    skip = int(sc.get("skip") or 0)         # ECR-1 later start: `candles` is the whole file, the run starts at candle skip
    series = None
    if htf:
        import sutr_htf  # noqa: E402
        ctx = E.build_context(candles, sc, True, sc.get("inputs"), E.Registry(None, None))   # DEV-103: the variant's own settings
        got = E.Engine(ctx)._history_series("M13", sutr_htf.series_m13) if skip else sutr_htf.series_m13(ctx)
        series = {k: [float(x) for x in v] for k, v in got.items()}
    t = _candle_times(candles)
    return side_from_engine(out, label + (" RAW_COMPARE" if raw else ""), t[skip:] if t else t, htf=series)


# =====================================================================================================================
# 11. Reports
# =====================================================================================================================
def _fmt(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


def md_report(reports: List[dict], families: Optional[dict] = None, title: str = "Parity report") -> str:
    L = [f"# {title}", ""]
    if reports and reports[0].get("label"):
        L += [f"**{reports[0]['label']}**", ""]
    if families:
        L += ["| family | status |", "|---|---|"] + [f"| {k} | {v} |" for k, v in families.items()] + [""]
    for rep in reports:
        L += [f"## {rep['run']}" + (f" ({rep['dataset']})" if rep.get("dataset") else ""), ""]
        L.append(f"- SUT-P: {rep['p'].get('kind')} {rep['p'].get('script', '') or ''} · SUT-R: {rep['r'].get('kind')} "
                 f"{rep['r'].get('sutr_version', '') or ''} · overlay: {rep.get('overlay') or '—'} · warm-up {rep['warmup']} · "
                 f"bars compared {rep['bars']['compared']} ({rep['bars']['first']}-{rep['bars']['last']}) · RAW_COMPARE "
                 f"re-run: {'yes' if rep['raw_rerun'] else 'no'} · X-PAR: **{rep['x_par']}**")
        L += ["", "| series | module | kind | status | agreement | first diff | last diff | class |", "|---|---|---|---|---|---|---|---|"]
        oos = []
        for r in rep["series"]:
            if r["verdict"] == OOS:
                oos.append(r["id"])
                continue
            share = f"{100 * r['share']:.2f}% ({r['agree']}/{r['n']})" if r.get("status") == "compared" and r.get("n") else "—"
            st = r["status"] if r["status"] != "compared" else r["verdict"]
            if "ndiff_raw" in r:
                st += f" (valid level; the raw field differs on {r['ndiff_raw']} bars)"
            L.append(f"| {r['id']} | {r['module']} | {r['kind']} | {st} | {share} | {_fmt(r.get('first'))} | "
                     f"{_fmt(r.get('last'))} | {r.get('cls', '—')} |")
        a, d = rep["alerts"], rep["drawings"]
        L += ["", f"- Series rows: {tally_text(rep['tally'])}"]
        idle = [r["id"] for r in rep["series"] + (rep["vp_r7"].get("rows") or []) if r["verdict"] == NEX]
        part = [f"{r['id']} {r['partly_recorded']['bars']} bars, {r['partly_recorded']['uncompared_members']} members not compared" for r in rep["series"] if r.get("partly_recorded")]
        if part:
            L.append(f"- PARTLY RECORDED (more members than SUT-P has slots, R-93): {'; '.join(part)}")
        gaps = [f"{r['id']} {r['max_abs_diff']:.2g} ({r['cls']})" for r in rep["series"] if r.get("max_abs_diff")]
        if gaps:
            L.append(f"- Largest raw difference of the float rows that differ anywhere: {', '.join(gaps)}")
        if idle:
            L.append(f"- NOT EXERCISED (na, 0 or empty on both sides on every compared bar): {len(idle)}: {', '.join(idle)}")
        L += [f"- NOT APPLICABLE {r['id']}: {r['reason']}" for r in rep["series"] + (rep["vp_r7"].get("rows") or []) if r["verdict"] == NAP]
        if a.get("status") == "compared":
            x = a["r14"]
            L.append(f"- Alerts ({a['note']}): SUT-P {a['n_p']}, SUT-R {a['n_r']}, equal as printed {a['n_common']} "
                     f"({100 * a['share']:.2f}%), equal under R-14 {a['n_equal_r14']}"
                     + (f" (prices to {x['decimals']} decimals at mintick {x['mintick']:g})" if x["applied"] else
                        f" (rule not used: {x['why_not']})")
                     + f"; P-only {a['n_p_only_r14']}, R-only {a['n_r_only_r14']} after both; first/last differing bar "
                     f"{_fmt(a['first'])}/{_fmt(a['last'])}; class {a['cls']} → **{a['verdict']}**")
        else:
            L.append(f"- Alerts: {a['status']} ({a['verdict']})")
        if d.get("status") == "compared":
            L.append(f"- Drawings ({d['note']}): SUT-P {d['n_p']}, SUT-R {d['n_r']} (+{d['r_out_of_list']} outside the "
                     f"list), matched {d['n_matched']} ({100 * d['share']:.2f}%); P-only {d['n_p_only']}, R-only "
                     f"{d['n_r_only']}; hidden dropped {d['hidden_dropped']}; class {d['cls']} → **{d['verdict']}**")
        else:
            L.append(f"- Drawings: {d['status']} ({d['verdict']})")
        need = [f"{r['id']} ({r['storage_half_needed']} bars)" for r in rep["series"] if r.get("storage_half_needed")]
        if need:
            L.append(f"- **FAIL, equal only with the storage half before the ATR is below {FLAT_ATR:g} (DEV-98, needs a ruling):** {', '.join(need)}")
        L += explained_md(explained([rep]))
        r7 = rep["vp_r7"]
        if r7.get("rows") is not None:
            L.append(f"- VP-R7: {r7['n_compared_rows']}/{r7['n_rows']} R1-R6 series compared ({tally_text(r7['tally'])}); D checks {r7['d_checks']} "
                     f"(need ≥ {r7['min_d_checks']}); SUT-R new-vs-time[1] violations {sum(r7['sutr_new_vs_time1_violations'].values())}"
                     f" → **{r7['verdict']}**")
        else:
            L.append(f"- VP-R7: {r7.get('status')} ({r7.get('verdict')})")
        if rep.get("c_nine_digit_per_module"):
            L.append(f"- Class (c) nine-digit comparison per module: {rep['c_nine_digit_per_module']}")
        if rep.get("sutr_checks", {}).get("dq_slot2_note"):
            L.append(f"- SUT-R check: {rep['sutr_checks']['dq_slot2_note']} ({rep['sutr_checks']['dq_slot2_nonzero_bars']} bars)")
        if rep.get("unmapped_p_plots"):
            L.append(f"- **SUT-P plots with no map entry ({len(rep['unmapped_p_plots'])}; X-PAR cannot be PASS):** "
                     + ", ".join(rep["unmapped_p_plots"]))
        for k, t in (("contract_unmapped", "Contract titles with no map entry"),
                     ("contract_missing_in_run", "Contract titles the SUT-P run does not carry")):
            if rep.get(k):
                L.append(f"- **{t} ({len(rep[k])}; X-PAR cannot be PASS):** " + ", ".join(rep[k]))
        if oos:
            L.append(f"- Out of scope (DEV-56, never counted): {', '.join(oos)}")
        if rep.get("notes"):
            L += [f"- Note: {x}" for x in rep["notes"]]
        L.append("")
    return "\n".join(L) + "\n"


def write_out(path: str, obj: dict, md: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False, default=jsonable)
    with open(os.path.splitext(path)[0] + ".md", "w", encoding="utf-8") as fh:
        fh.write(md)


def exit_code(families: Dict[str, str]) -> int:
    v = list(families.values())
    if any(x == FAIL for x in v):
        return 1
    if v and all(x == PASS for x in v):
        return 0
    return 3


# =====================================================================================================================
# 12. VP-C3 dataset rule
# =====================================================================================================================
VPC3_DATASETS = ("NQ_1h", "ES_5m", "GC_1h", "BTC_1h")


def vpc3(reports: List[dict], others: Iterable[dict] = ()) -> dict:
    """VP-C3: §1.2 parity on ≥ 2 datasets per output, on every dataset for the M17 outputs (DEV-56: no M22/M23). DEV-92: at
    least one pair, of these or of `others` (the stress pairs), must have a value on the output, and a difference on any pair fails it."""
    others = list(others)
    idle = set(unexercised(list(reports) + others))
    per: Dict[str, dict] = {}
    for rep in reports:
        ds = rep.get("dataset")
        for r in rep["series"]:
            if not r.get("vp_c3") or r["verdict"] in (OOS, NAP):
                continue
            o = per.setdefault(r["id"], {"module": r["module"], "pass": [], "idle": [], "fail": [], "not_run": []})
            key = {PASS: "pass", P15: "pass", P98: "pass", FAIL: "fail", NEX: "idle"}.get(r["verdict"], "not_run")
            o[key].append(ds)
            o["r15"] = max(o.get("r15", 0), NAMED.index(r["verdict"]) + 1 if r["verdict"] in NAMED else 0)
    for rep in others:
        for r in rep.get("series") or []:
            if r["verdict"] == FAIL and r["id"] in per:
                per[r["id"]]["fail"].append(rep.get("dataset") or rep.get("label") or "other pair")
    for oid, o in per.items():
        need = set(VPC3_DATASETS) if o["module"] == "M17" else None
        ok = set(o["pass"] + o["idle"]) & set(VPC3_DATASETS)
        if o["fail"]:
            o["verdict"] = FAIL
        elif (need and ok >= need) or (not need and len(ok) >= 2):
            o["verdict"] = NEX if oid in idle else NAMED[o["r15"] - 1] if o["r15"] else PASS
        else:
            o["verdict"] = NOT_RUN if not ok else INCOMPLETE
    mods: Dict[str, str] = {}
    for o in per.values():
        mods.setdefault(o["module"], [])
        mods[o["module"]].append(o["verdict"])        # type: ignore[attr-defined]
    idle &= set(per)
    return {"outputs": per, "modules": {m: no_plain_pass(verdict_of(v), [x for x in v if x == NEX]) for m, v in mods.items()},
            "verdict": no_plain_pass(verdict_of([o["verdict"] for o in per.values()]), sorted(idle)) if per else NOT_RUN,
            "not_exercised": sorted(idle),
            "datasets": sorted({rep.get("dataset") for rep in reports if rep.get("dataset")})}


# =====================================================================================================================
# 13. CLI
# =====================================================================================================================
def _tag_pairs(results: str, tag_p: Optional[str], tag_r: Optional[str]) -> List[Tuple[str, str]]:
    if tag_p:
        return [(tag_p, tag_r or ("apex_py" + tag_p[4:] if tag_p.startswith("apex") else tag_p + "_py"))]
    if not os.path.isdir(results):
        return []
    out = []
    for d in sorted(os.listdir(results)):
        if d.startswith("apex") and not d.startswith("apex_py") and os.path.isdir(os.path.join(results, d)):
            out.append((d, "apex_py" + d[4:]))
    return out


def cmd_stress(a: argparse.Namespace) -> int:
    tmap = load_map(a.map, a.overlay, _p_titles(a.p_titles))
    if a.extra_layers:
        tmap["drawings"] = dict(tmap["drawings"], extra_layers=True)
    res = Residuals(read_json(a.residuals) if a.residuals else None)
    contract = _contract(a)
    man = read_json(a.manifest)
    data_dir = os.path.dirname(os.path.abspath(a.manifest))
    outd = os.path.dirname(os.path.dirname(os.path.abspath(a.out))) if a.out else None
    only = [s for s in (a.only or "").split(",") if s]
    pairs = _tag_pairs(a.results, a.tag_p, a.tag_r)
    notes: List[str] = []
    reports: List[dict] = []
    verdicts_same: Dict[str, bool] = {}
    if not pairs or not any(os.path.isdir(os.path.join(a.results, p)) for p, _ in pairs):
        notes.append(f"no SUT-P stress results under {a.results} (tags apex*: the SUT-P stress stage needs "
                     "contracts/apex.json, G12); nothing compared")
    for tp, tr in pairs:
        pdir = os.path.join(a.results, tp)
        if not os.path.isdir(pdir):
            notes.append(f"{tp}: no results directory")
            continue
        mpath = os.path.join(outd, "manifests", tr + ".json") if outd else None
        m = read_json(mpath) if (mpath and os.path.isfile(mpath)) else man
        scen = {s["id"]: s for s in m["scenarios"]}
        ids = sorted(f[:-5] for f in os.listdir(pdir) if f.endswith(".json") and f[:-5] in scen)
        if only:
            ids = [i for i in ids if any(i.startswith(o) for o in only)]
        if a.dry_run:
            drop = [i for i in ids if str(scen[i].get("source", "")).lower() != "synthetic"]
            if drop:
                notes.append(f"dry run: {', '.join(drop)} skipped (manifest source not 'synthetic')")
            ids = [i for i in ids if i not in drop]
        for sid in ids:
            sc = scen[sid]
            try:
                P = load_side(os.path.join(pdir, sid + ".json"), f"SUT-P {tp}/{sid}")
                p2 = os.path.join(a.results, "p2_" + tp, sid + ".json")
                if os.path.isfile(p2):                             # absent: its rows read "title-map miss (SUT-P)", NOT RUN
                    add_probe2(P, load_side(p2, f"SUT-P probe 2 {tp}/{sid}"))
            except ParityError as e:
                notes.append(f"{tp}/{sid}: {e}")
                reports.append({"run": f"{tp}/{sid}", "error": str(e), "x_par": FAIL, "series": [], "alerts": {},
                                "drawings": {}, "vp_r7": {}})
                continue
            candles = load_candles(os.path.join(data_dir, sc["files"]["json"]))
            R = sutr_side(candles, sc)
            rfile = os.path.join(a.results, tr, sid + ".json")
            rep_notes = []
            if os.path.isfile(rfile):
                try:
                    Rf = load_side(rfile, f"SUT-R file {tr}/{sid}")
                    bad = [t for t, v in Rf.plots.items() if t in R.plots and
                           any(not same("float", x, y) for x, y in zip(v, R.plots[t]))]
                    rep_notes.append(f"SUT-R result file {tr}/{sid}.json " + ("matches the in-process re-run" if not bad else
                                     f"DIFFERS from the in-process re-run on {len(bad)} plots (version skew?): {bad[:4]}"))
                except ParityError as e:
                    rep_notes.append(f"SUT-R result file unreadable: {e}")
            warm = a.warmup if a.warmup is not None else _contract_warmup(P)
            rep = compare_runs(P, R, tmap, raw_fn=lambda c=candles, s=sc: sutr_side(c, s, raw=True), res=res, warmup=warm,
                               label=f"{tp} vs SUT-R / {sid}", dry=a.dry_run, contract=contract, title_check=a.contract != "none", candles=candles, scenario=sc or {})
            rep["notes"] = rep_notes
            reports.append(rep)
            sp, sr = os.path.join(a.results, tp, "summary.json"), os.path.join(a.results, tr, "summary.json")
            if os.path.isfile(sp) and os.path.isfile(sr):
                vp, vr = read_json(sp)["results"].get(sid, {}), read_json(sr)["results"].get(sid, {})
                verdicts_same[f"{tp}/{sid}"] = {k: v.get("status") for k, v in vp.items()} == {k: v.get("status") for k, v in vr.items()}
    xs = [r["x_par"] for r in reports]
    vpc4_bar = verdict_of(xs) if xs else NOT_RUN
    compared_ids = {r["run"].rsplit("/", 1)[-1].strip() for r in reports if r.get("run")}
    missing = sorted(set(s["id"] for s in man["scenarios"]) - compared_ids)
    if missing:
        notes.append(f"VP-C4 coverage: {len(missing)} manifest scenario(s) not compared: {', '.join(missing[:8])}"
                     + (" ..." if len(missing) > 8 else ""))
    if verdicts_same and not all(verdicts_same.values()):
        vpc4 = FAIL
    elif vpc4_bar in (PASS, P14) and (len(verdicts_same) < len(reports) or missing):
        vpc4 = INCOMPLETE          # per-bar parity alone, or check_stress verdicts not on every run, or S01-S50 not all run
    else:
        vpc4 = vpc4_bar
    r7s = [r["vp_r7"].get("verdict", NOT_RUN) for r in reports if r.get("vp_r7")]
    idle, idle7 = unexercised(reports), unexercised(reports, "vp_r7")
    notes += [f"{f}: {idle_text(i)}" for f, i in (("X-PAR", idle), ("VP-R7", idle7)) if i]
    fam = {"X-PAR": no_plain_pass(verdict_of(xs), idle) if xs else NOT_RUN, "VP-C4": vpc4,
           "VP-R7": no_plain_pass(verdict_of(r7s), idle7) if r7s else NOT_RUN,
           "VP-C3": NOT_RUN}
    notes.append("VP-C3 is decided on NQ 1h, ES 5m, GC 1h and BTC 1h dataset runs (`parity.py vpc3`), not on the stress suite")
    obj = {"schema": SCHEMA, "label": DRY_LABEL if a.dry_run else "", "families": fam, "verdicts_identical": verdicts_same,
           "notes": notes, "runs": reports}
    if a.out:
        write_out(a.out, obj, md_report(reports, fam, "Parity (G3) · stress" + (" · " + DRY_LABEL if a.dry_run else "")) +
                  "\n" + "\n".join(f"- {x}" for x in notes) + "\n")
    blocked = sorted({b for r in reports for b in r.get("pass_blocked_by", [])})
    print(json.dumps({"families": fam, "runs": len(reports), "pass_blocked_by": blocked, "notes": notes[:6]}, ensure_ascii=False))
    return exit_code(fam)


def _contract_warmup(P: Side) -> int:
    c = P.meta.get("contract")
    if c and os.path.isfile(c):
        try:
            return int(read_json(c).get("warmup") or 0)
        except (ValueError, OSError, json.JSONDecodeError):
            return 0
    return 0


def _contract(a: argparse.Namespace) -> Optional[dict]:
    """The contract whose titles must all be mapped and exported; none for an overlay (an older build) or --contract none."""
    if a.overlay or a.contract == "none":
        return None
    if not os.path.isfile(a.contract):
        raise ParityError(f"no contract {a.contract} (--contract none skips the title check)")
    return read_json(a.contract)


def cmd_coverage(a: argparse.Namespace) -> int:
    c = _contract(a)
    if c is None:
        raise ParityError("coverage needs a contract")
    cov = coverage(load_map(a.map, None, _p_titles(a.p_titles)), c, probe_file_titles(a.probe) if a.probe else None,
                   load_side(a.p, "SUT-P") if a.p else None, probe_file_titles(a.probe2) if a.probe2 else None)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(dict(cov, schema=SCHEMA), fh, indent=1, ensure_ascii=False)
    print(json.dumps({k: (len(v) if isinstance(v, list) and len(v) > 12 else v) for k, v in cov.items()}, ensure_ascii=False))
    return 0 if cov["complete"] else 1


def _p_titles(path: Optional[str]) -> Optional[Dict[str, str]]:
    if not path:
        return None
    d = read_json(path)
    d = d.get("parity_titles", d)
    if not isinstance(d, dict):
        raise ParityError("--p-titles: expected {id: title} or {'parity_titles': {id: title}}")
    return d


def cmd_compare(a: argparse.Namespace) -> int:
    tmap = load_map(a.map, a.overlay, _p_titles(a.p_titles))
    if a.extra_layers:
        tmap["drawings"] = dict(tmap["drawings"], extra_layers=True)
    res = Residuals(read_json(a.residuals) if a.residuals else None)
    candles = load_candles(a.candles) if a.candles else None
    sc = read_json(a.scenario) if a.scenario else None
    P = load_side(a.p, "SUT-P")
    if a.p2:
        add_probe2(P, load_side(a.p2, "SUT-P probe 2"))
    if a.p_mintick is not None:                               # run_pinets.mjs names the symbol in its output, not the tick
        if P.meta.get("mintick") not in (None, a.p_mintick):
            raise ParityError(f"--p-mintick {a.p_mintick:g}: the SUT-P run says {P.meta['mintick']}")
        P.meta["mintick"] = a.p_mintick
    if candles and not a.r and "skip" not in (sc or {}) and P.meta.get("skip"):
        sc = dict(sc or {}, skip=int(P.meta["skip"]))         # the in-process SUT-R starts where the SUT-P run did (ECR-1)
    if a.r:
        R = load_side(a.r, "SUT-R", times=_candle_times(candles) if candles else None)
    elif candles is not None:
        R = sutr_side(candles, sc)
    else:
        raise ParityError("compare needs --r or --candles (to run SUT-R in process)")
    raw = load_side(a.r_raw, "SUT-R RAW_COMPARE") if a.r_raw else None
    raw_fn = (lambda: sutr_side(candles, sc, raw=True)) if (raw is None and candles is not None) else None
    rep = compare_runs(P, R, tmap, raw=raw, raw_fn=raw_fn, res=res, warmup=a.warmup or 0, label=a.label or "compare",
                       dataset=a.dataset, dry=a.dry_run, contract=_contract(a), title_check=a.contract != "none", candles=candles, scenario=sc or {})
    fam = {"X-PAR": no_plain_pass(rep["x_par"], unexercised([rep])), "VP-R7": no_plain_pass(rep["vp_r7"].get("verdict", NOT_RUN), unexercised([rep], "vp_r7"))}
    if a.out:
        write_out(a.out, {"schema": SCHEMA, "families": fam, "runs": [rep]}, md_report([rep], fam))
    print(json.dumps({"families": fam, "series_fail": [r["id"] for r in rep["series"] if r["verdict"] == FAIL][:10],
                      "pass_blocked_by": rep["pass_blocked_by"], "unmapped_p_plots": rep["unmapped_p_plots"][:10],
                      "series_not_run": sum(r["verdict"] == NOT_RUN for r in rep["series"])}, ensure_ascii=False))
    return exit_code(fam)


def cmd_vpc3(a: argparse.Namespace) -> int:
    reps = []
    for p in a.reports:
        d = read_json(p)
        reps += d.get("runs", [d])
    v = vpc3(reps)
    fam = {"VP-C3": v["verdict"]}
    if a.out:
        L = ["# VP-C3 (module parity, DEV-56/57)", "", f"Datasets: {', '.join(v['datasets']) or '—'}", "",
             "| output | module | pass | fail | not run | verdict |", "|---|---|---|---|---|---|"]
        for oid, o in sorted(v["outputs"].items(), key=lambda x: (x[1]["module"], x[0])):
            L.append(f"| {oid} | {o['module']} | {', '.join(o['pass'])} | {', '.join(o['fail'])} | "
                     f"{', '.join(str(x) for x in o['not_run'])} | {o['verdict']} |")
        write_out(a.out, {"schema": SCHEMA, "families": fam, "vpc3": v}, "\n".join(L) + "\n")
    print(json.dumps({"families": fam, "modules": v["modules"]}, ensure_ascii=False))
    return exit_code(fam)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("mode", nargs="?", choices=("compare", "stress", "vpc3", "coverage"), help="default: stress when --results is given")
    ap.add_argument("--map", default=None, help="title map (default parity/title_map_sutr.json)")
    ap.add_argument("--overlay", default=None, help="title-map overlay, e.g. S11 (dry run only)")
    ap.add_argument("--p-titles", default=None, help="JSON {id: SUT-P title} (or contracts/apex.json with parity_titles)")
    ap.add_argument("--extra-layers", action="store_true", help="SUT-P also draws layers outside the DOL-only list (V-MAXOBJ, DEV-101)")
    ap.add_argument("--residuals", default=None, help="JSON with named register cases and triage verdicts")
    ap.add_argument("--contract", default=CONTRACT_PATH, help="contract whose titles must all be mapped and exported "
                    "(default contracts/apex.json; 'none' skips the check and blocks PASS; unused with --overlay)")
    ap.add_argument("--probe2", default=None, help="coverage: parity/p2_probe.pine")
    ap.add_argument("--probe", default=None, help="coverage: probe file whose plot titles are checked")
    ap.add_argument("--warmup", type=int, default=None)
    ap.add_argument("--p-mintick", type=float, default=None,
                    help="compare: the tick of the SUT-P run's symbol, for a run file without it (alerts, R-14)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dry-run", action="store_true", help=f"synthetic scenarios only; output labelled '{DRY_LABEL}'")
    # stress
    ap.add_argument("--results", default=None)
    ap.add_argument("--manifest", default=os.path.join(ROOT, "apex", "validation", "stress", "out", "manifest.json"))
    ap.add_argument("--tag-p", default=None)
    ap.add_argument("--tag-r", default=None)
    ap.add_argument("--only", default=None)
    # compare
    ap.add_argument("--p", default=None)
    ap.add_argument("--p2", default=None, help="the same run with parity/p2_probe.pine (DEV-89)")
    ap.add_argument("--r", default=None)
    ap.add_argument("--r-raw", default=None)
    ap.add_argument("--candles", default=None)
    ap.add_argument("--scenario", default=None)
    ap.add_argument("--dataset", default=None)
    ap.add_argument("--label", default=None)
    # vpc3
    ap.add_argument("--reports", nargs="*", default=None)
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    a = build_parser().parse_args(argv)
    mode = a.mode or ("stress" if a.results else ("vpc3" if a.reports else "compare"))
    try:
        if mode == "stress":
            if not a.results:
                raise ParityError("stress needs --results")
            return cmd_stress(a)
        if mode == "vpc3":
            return cmd_vpc3(a)
        if mode == "coverage":
            return cmd_coverage(a)
        if not a.p:
            raise ParityError("compare needs --p")
        return cmd_compare(a)
    except ParityError as e:
        print(f"parity: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
