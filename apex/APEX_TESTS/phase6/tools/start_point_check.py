"""start_point_check: the start-point checker for P6-S1 / VP-R3 (OFFLINE_TOOLCHAIN T5) under ARCH §20.2 R-65.

Given two runs of the same system on the same data, the later run started at a later chart bar, this tool computes
for each P6-S1 output (marker event, state, stop, CRR′, targets):
    - the agreement over the last 1,000 compared bars (gated at >= 98%, every disagreement counted);
    - `bars_to_converge` (last disagreeing bar + 1 - the later start), over all disagreements, over the attributed
      ones and over the unattributed ones; the strict 2·H rule gates the unattributed ones;
    - the attributed disagreements separately (count, bars_to_converge, episodes, longest episode, causes).
It also runs the two P6-S1 identity checks: Draw Score identical on the last 1,000 bars (VP W9, DEV-3) and
"K4 gate on" identical there where both runs hold >= 2·W_cal + H + 513 bars before that window, else NOT RUN
(DEV-48, ARCH §20.2 R-39).

Contract
    ARCH §20.2 R-65 and VALIDATION_PLAN DEV-49 (which amends P6-S1 as amended by DEV-3, and §1.3 as amended by DEV-47);
    DEV-48 (K4); VALIDATION_PLAN §3.4 P6-S1 procedure (>= W_cal + H + 513 bars after the larger skip); the harness's
    `repaint_test.mjs --mode start` for the comparison (`same()`, 1e-9 relative, na == na) and `bars_to_converge`.
    The same rule binds SUT-R, VP-R3, AC-5 and the milestone gate after S9, S14 and S20.

Attribution (R-65 / DEV-49, exactly; readings where the text is silent are in notes/start_point.md, SP-*)
    - A marker-event disagreement at emission bar e (qualifying bar q = e in FAST, q = e - 1 in BALANCED) is
      attributed when, on q or on e, the run without that marker shows plot 17 = N0, N5, N7, N8, N15, N16 or N19;
      or when the two runs differ, on q or on e, in the V check's history-dependent parts: Hys-B in or out of
      {EXPANDED, WARMUP}, or the cone status allowed or not by "Range needed". N18 never attributes.
    - A state disagreement on t is attributed when a marker-event disagreement lies in [t - H - 1, t].
    - A stop or CRR′ disagreement on t is attributed when either run is LIVE on t (plot 1 != 0) and a marker-event
      disagreement lies in [t - H - 1, t].
    - For these windows every bar before the later run's first bar counts as a marker-event disagreement.
    - Targets: `attribute_targets()` is the single hook for the S9 milestone T5 target ruling (ARCH §20.2 R-67 typed
      provenance attribution, R-68 seed-law class for the ATR-unit distances, VALIDATION_PLAN DEV-50). The ruling was
      not in ARCH when this tool was started (it was being written as the tool was finished), so the hook implements
      R-65's unchanged strict rule as a placeholder (no target disagreement is attributed) and every report says so
      (`target_rule`, `target_rule_final`). TODO: implement R-67 / R-68 in the hook.

Inputs (one per run; file paths or dicts)
    - SUT-R: the dict `sutr_engine.run()` returns (`records` by field name, `meta` with H, mode, inputs.rangeNeeded,
      hc.W_cal), or a JSON / JSON.gz dump of it. SUT-R's meta has no start offset: give it as `skip` in the dump's meta,
      or pass `offset`.
    - PineTS (`run_pinets.mjs --out`, with the probe appended): `plots` by title (README "The per-bar record" titles,
      mapped to field names by TITLE_TO_FIELD), `times`, `meta.skip`. Na is null there.
    - Or a plain {field: [values]} mapping.
    Fields read: markEvt, sgState, stop, crrP, tgtUp, tgtDn, dUp, dDn, reasonCode, vState, coneStatus; dsUp, dsDn and
    k4On for the identity checks. vState numbers are the exported codes of ARCH §20.2 R-73 (WARMUP -1 ... EXPANDED
    2, sutr_types.vstate_code), coneStatus numbers SUT-R's (ConeStatus; integration A-42); a probe with other
    numbers passes its mapping (`Codes`).

Bars are indexed in the earlier run's bars (i); the later run's bar j = i - d, d = later start - earlier start.

Run (preparation only: do not run it on real data before Phase 6 reads P6-S1; VALIDATION_PLAN is frozen):
    $PY -I apex/APEX_TESTS/phase6/tools/start_point_check.py EARLY.json LATE.json --H 60 --mode FAST --out REPORT.json
    exit 0 = PASS, 1 = FAIL, 3 = INCOMPLETE (nothing failed, but a precondition or the K4 identity is NOT RUN),
    2 = input error.
"""
from __future__ import annotations

import argparse
import bisect
import gzip
import json
import math
import os
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.normpath(os.path.join(HERE, "..", "ref"))
if REF_DIR not in sys.path:
    sys.path.insert(0, REF_DIR)

from sutr_types import ConeStatus, Mode, Reason, VState, WARMUP_BARS, vstate_code  # noqa: E402  (numbers SUT-R exports)

TOOL_VERSION = "1.0"
RULE = ("ARCH §20.2 R-65 / VALIDATION_PLAN DEV-49 (P6-S1 as amended by DEV-3; §1.3 as amended by DEV-47); "
        "DEV-48 / R-39 for K4; VP W9 for Draw Score")

#: The target rule in force. PLACEHOLDER until the S9 milestone T5 ruling (draft ARCH §20.2 R-67, VALIDATION_PLAN
#: DEV-50) is in ARCH; then `attribute_targets()` implements it and these two constants change with it.
TARGET_RULE = ("strict 2·H, no target disagreement attributed (R-65 'targets: the strict 2·H rule is unchanged'). "
               "PLACEHOLDER: the S9 milestone T5 target ruling (ARCH §20.2 R-67 typed provenance attribution W/P/U/S "
               "with the 2% cap; R-68 seed-law class for the ATR-unit distance plots; VALIDATION_PLAN DEV-50) is not "
               "implemented; TODO replace attribute_targets()")
TARGET_RULE_FINAL = False

#: plot 17 codes that attribute a marker disagreement (R-65, DEV-49); N18 never attributes
ATTR_CODES: frozenset = frozenset(int(c) for c in (Reason.N0_WARMUP, Reason.N5_VOL_EXPANDED, Reason.N7_NO_RANGE,
                                                   Reason.N8_H_TOO_SHORT, Reason.N15_LEVEL_MARKED,
                                                   Reason.N16_COOLDOWN, Reason.N19_SCENARIO_LIVE))
assert int(Reason.N18_CONFIRMING) not in ATTR_CODES

TAIL = 1000            # P6-S1: the last 1,000 bars
MIN_AGREE = 0.98       # P6-S1: >= 98% agreement
TOL = 1e-9             # harness same(): relative 1e-9, na == na

#: P6-S1 outputs -> the record fields compared for each (the targets group: SP-1 in notes/start_point.md)
OUTPUTS: Dict[str, Tuple[str, ...]] = {
    "marker": ("markEvt",),
    "state": ("sgState",),
    "stop": ("stop",),
    "crrP": ("crrP",),
    "targets": ("tgtUp", "tgtDn", "dUp", "dDn"),
}
AUX_FIELDS = ("reasonCode", "vState", "coneStatus")
DS_FIELDS = ("dsUp", "dsDn")
K4_FIELD = "k4On"

#: README "The per-bar record" plot titles of the fields this tool reads (titles provisional, AI-R6)
TITLE_TO_FIELD: Dict[str, str] = {
    "APEX state −1/0/+1 [L4]": "sgState",
    "APEX marker event −1/0/+1 [L4]": "markEvt",
    "Target ▲ price [L1]": "tgtUp",
    "Target ▼ price [L1]": "tgtDn",
    "Dist ▲ ATR [L2]": "dUp",
    "Dist ▼ ATR [L2]": "dDn",
    "Draw Score ▲ [K2·L4]": "dsUp",
    "Draw Score ▼ [K2·L4]": "dsDn",
    "Stop price [L3]": "stop",
    "CRR′ [L2]": "crrP",
    "Vol percentile [L2]": "volPct",
    "Reason code N [—]": "reasonCode",
    "K4 gate on [—]": "k4On",
    "_p up formT": "tgtFormTUp",
    "_p dn formT": "tgtFormTDn",
    "_p ATR14": "atr14",
    "_p Hys-B": "vState",
    "_p cone status": "coneStatus",
}

RANGE_PROV = "Provisional allowed"
RANGE_FULL = "Full"


class InputError(ValueError):
    """The two runs cannot be compared (missing field, misaligned bars, inconsistent H / mode)."""


# =====================================================================================================================
# 1. Values: na and the harness comparison
# =====================================================================================================================


def isna(v: Any) -> bool:
    """Pine na: None (JSON null, SUT-R int/object na) or a float NaN."""
    return v is None or (isinstance(v, float) and math.isnan(v))


def same(a: Any, b: Any, tol: float = TOL) -> bool:
    """`repaint_test.mjs` same(): na == na; numbers |a - b| <= tol·max(1, |a|, |b|); anything else by equality."""
    if isna(a):
        return isna(b)
    if isna(b):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        a, b = float(a), float(b)
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def as_int(v: Any) -> Optional[int]:
    """An integer code (plot 17, vState, coneStatus, plot 1-2) or None for na; 5.0 -> 5."""
    if isna(v):
        return None
    f = float(v)
    if not f.is_integer():
        raise InputError(f"non-integer code value {v!r}")
    return int(f)


def side_of(v: Any) -> int:
    """Plot 1 / plot 2 value as a side: +1, -1, or 0 (0 and na: no marker / not LIVE)."""
    x = as_int(v)
    return 0 if x is None else (1 if x > 0 else (-1 if x < 0 else 0))


# =====================================================================================================================
# 2. Inputs
# =====================================================================================================================


@dataclass
class Codes:
    """Numbers of the probe-only states (SUT-R's by default; integration A-42: the comparison layer must map)."""
    vstate_block: frozenset = frozenset({vstate_code(VState.WARMUP), vstate_code(VState.EXPANDED)})   # §12.2; R-73
    cone_allowed_prov: frozenset = frozenset({int(ConeStatus.PROVISIONAL), int(ConeStatus.NORMAL)})  # default input
    cone_allowed_full: frozenset = frozenset({int(ConeStatus.NORMAL)})               # "Range needed" = Full
    # U0 and NONE are never allowed (§12.2; R-47 "U0 fails N7 in both Range needed settings")


@dataclass
class Run:
    """One run's per-bar record, normalised to field name -> list."""
    rec: Dict[str, List[Any]]
    n: int
    times: Optional[List[Any]] = None
    skip: Optional[int] = None
    H: Optional[int] = None
    mode: Optional[str] = None
    range_needed: Optional[str] = None
    w_cal: Optional[int] = None
    label: str = ""


def _open_json(path: str) -> Any:
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def _norm_mode(m: Any) -> Optional[str]:
    if m is None:
        return None
    if isinstance(m, int) and not isinstance(m, bool):
        return Mode(m).name
    s = str(m).strip().upper()
    if s not in ("FAST", "BALANCED"):
        raise InputError(f"unknown mode {m!r} (FAST or BALANCED)")
    return s


def _norm_range(r: Any) -> Optional[str]:
    if r is None:
        return None
    s = str(r).strip().lower()
    if s == "full":
        return RANGE_FULL
    if s.startswith("provisional"):
        return RANGE_PROV
    raise InputError(f"unknown 'Range needed for markers' value {r!r} ('{RANGE_PROV}' or '{RANGE_FULL}')")


def load_run(src: Any, label: str = "", title_map: Optional[Mapping[str, str]] = None) -> Run:
    """A run from a path (.json / .json.gz), a SUT-R `run()` dict, a PineTS export dict or a {field: list} mapping."""
    d = _open_json(src) if isinstance(src, str) else src
    if not isinstance(d, Mapping):
        raise InputError(f"{label or src}: not a mapping")
    tmap = dict(TITLE_TO_FIELD)
    tmap.update(title_map or {})
    meta = dict(d.get("meta") or {})
    if isinstance(d.get("records"), Mapping):
        rec = {str(k): list(v) for k, v in d["records"].items()}
    elif isinstance(d.get("plots"), Mapping):
        rec = {tmap.get(str(k), str(k)): list(v) for k, v in d["plots"].items()}
    else:
        rec = {str(k): list(v) for k, v in d.items() if k not in ("meta", "times", "alerts", "drawings")
               and isinstance(v, (list, tuple))}
    lens = {len(v) for v in rec.values()}
    if len(lens) != 1:
        raise InputError(f"{label}: record fields have different lengths {sorted(lens)}")
    n = lens.pop()
    times = d.get("times") if d.get("times") is not None else meta.get("times")
    if times is not None and len(times) != n:
        raise InputError(f"{label}: {len(times)} times for {n} bars")
    inputs = meta.get("inputs") or {}
    hc = meta.get("hc") or {}
    w_cal = meta.get("W_cal", hc.get("W_cal"))
    return Run(rec=rec, n=n, times=list(times) if times is not None else None,
               skip=None if meta.get("skip") is None else int(meta["skip"]),
               H=None if meta.get("H") is None else int(meta["H"]), mode=_norm_mode(meta.get("mode")),
               range_needed=_norm_range(inputs.get("rangeNeeded", meta.get("rangeNeeded"))),
               w_cal=None if w_cal is None else int(w_cal), label=label)


def sutr_dump(out: Mapping[str, Any], skip: int, path: Optional[str] = None) -> Dict[str, Any]:
    """The JSON shape this tool reads, from a SUT-R `run()` output and its start offset (`skip` = the first chart bar
    of the run in the data's indexing; the harness's --skip). Writes it when `path` is given (.gz compresses)."""
    keep = ("H", "mode", "inputs", "hc", "n", "tf", "symbol", "sutr_version")
    d = {"meta": {**{k: out["meta"][k] for k in keep if k in out["meta"]}, "skip": int(skip)},
         "records": {k: list(v) for k, v in out["records"].items()}}
    if path:
        op = gzip.open if path.endswith(".gz") else open
        with op(path, "wt", encoding="utf-8") as fh:
            json.dump(d, fh)
    return d


# =====================================================================================================================
# 3. The aligned comparison
# =====================================================================================================================


class Comparison:
    """Two runs aligned on the earlier run's bar index i. The later run covers [d, d + late.n); compared bars are
    [d, N) with N = min(early.n, d + late.n). Read-only views for the attribution rules and the target hook."""

    def __init__(self, early: Run, late: Run, *, offset: Optional[int], H: int, mode: str, range_needed: str,
                 w_cal: Optional[int], tail: int, min_agree: float, tol: float, codes: Codes):
        self.early, self.late = early, late
        self.d = self._offset(early, late, offset)
        if self.d < 1:
            raise InputError(f"the later run must start at a later bar (offset {self.d})")
        self.N = min(early.n, self.d + late.n)
        if self.N <= self.d:
            raise InputError("no common bars")
        self._check_times()
        self.H, self.mode, self.range_needed, self.w_cal = H, mode, range_needed, w_cal
        self.two_h = 2 * H
        self.tail, self.min_agree, self.tol, self.codes = tail, min_agree, tol, codes
        self.tail_lo = max(self.d, self.N - tail)
        self.cone_allowed = codes.cone_allowed_full if range_needed == RANGE_FULL else codes.cone_allowed_prov
        self.target_results: Dict[str, "TargetAttribution"] = {}   # filled in OUTPUTS["targets"] order

    @staticmethod
    def _offset(early: Run, late: Run, offset: Optional[int]) -> int:
        if offset is not None:
            return int(offset)
        if early.skip is not None and late.skip is not None:
            return late.skip - early.skip
        if early.times is not None and late.times:
            try:
                return early.times.index(late.times[0])
            except ValueError:
                raise InputError("the later run's first bar time is not in the earlier run") from None
        if late.skip is not None and early.skip is None:
            return late.skip            # the earlier run is taken to start at bar 0 of the data
        raise InputError("cannot align the runs: give `offset`, meta.skip in both runs, or times in both runs")

    def _check_times(self) -> None:
        if self.early.times is None or self.late.times is None:
            return
        for i in range(self.d, self.N):
            if self.early.times[i] != self.late.times[i - self.d]:
                raise InputError(f"bar times differ at earlier bar {i} / later bar {i - self.d}: "
                                 f"{self.early.times[i]} vs {self.late.times[i - self.d]}")

    # ---- per-bar reads -----------------------------------------------------------------------------------------------
    def has(self, name: str) -> bool:
        return name in self.early.rec and name in self.late.rec

    def need(self, *names: str) -> None:
        miss = [f"{r.label or 'run'}:{n}" for n in names for r in (self.early, self.late) if n not in r.rec]
        if miss:
            raise InputError("missing record fields " + ", ".join(miss))

    def E(self, name: str, i: int) -> Any:
        """The earlier run's value on bar i (None outside it)."""
        return self.early.rec[name][i] if 0 <= i < self.early.n else None

    def L(self, name: str, i: int) -> Any:
        """The later run's value on bar i (None before its first bar or after its last)."""
        j = i - self.d
        return self.late.rec[name][j] if 0 <= j < self.late.n else None

    def in_late(self, i: int) -> bool:
        return self.d <= i < self.d + self.late.n

    def value(self, run: str, name: str, i: int) -> Any:
        return self.E(name, i) if run == "earlier" else self.L(name, i)

    def disagreements(self, name: str, lo: Optional[int] = None, hi: Optional[int] = None) -> List[int]:
        lo = self.d if lo is None else lo
        hi = self.N if hi is None else hi
        return [i for i in range(lo, hi) if not same(self.E(name, i), self.L(name, i), self.tol)]

    def live(self, i: int) -> bool:
        """Either run LIVE on bar i: plot 1 (live scenario side) != 0."""
        return side_of(self.E("sgState", i)) != 0 or side_of(self.L("sgState", i)) != 0

    def j(self, i: int) -> int:
        return i - self.d


# =====================================================================================================================
# 4. Attribution (R-65 / DEV-49)
# =====================================================================================================================


def _vpart_diffs(c: Comparison, b: int) -> List[str]:
    """V check history-dependent parts that differ between the runs on bar b (both runs must hold bar b; an na value
    cannot support an attribution, SP-4)."""
    if not (c.d <= b < c.N):
        return []
    out = []
    ve, vl = as_int(c.E("vState", b)), as_int(c.L("vState", b))
    if ve is not None and vl is not None and (ve in c.codes.vstate_block) != (vl in c.codes.vstate_block):
        out.append("HysB")
    ce, cl = as_int(c.E("coneStatus", b)), as_int(c.L("coneStatus", b))
    if ce is not None and cl is not None and (ce in c.cone_allowed) != (cl in c.cone_allowed):
        out.append("cone")
    return out


def attribute_marker(c: Comparison, e: int) -> Tuple[bool, Dict[str, Any]]:
    """R-65 for one marker-event disagreement at emission bar e. Returns (attributed, detail)."""
    q = e if c.mode == "FAST" else e - 1
    se, sl = side_of(c.E("markEvt", e)), side_of(c.L("markEvt", e))
    # the markers one run shows and the other does not: (run without the marker, side of the marker)
    missing = []
    if se != 0 and se != sl:
        missing.append(("later", se))
    if sl != 0 and sl != se:
        missing.append(("earlier", sl))
    codes_hit: List[str] = []
    per_missing_ok = []
    for run, side in missing:
        hit = None
        for b in ((q, e) if q != e else (e,)):
            if run == "later" and not c.in_late(b):
                continue             # SP-3: no plot 17 before the later run's first bar
            code = as_int(c.value(run, "reasonCode", b))
            if code is not None and code in ATTR_CODES:
                hit = f"N{code}@{'q' if b == q and q != e else 'e'}({run} lacks {'+1' if side > 0 else '-1'})"
                break
        per_missing_ok.append(hit is not None)
        if hit:
            codes_hit.append(hit)
    code_ok = bool(missing) and all(per_missing_ok)      # SP-2: every missing marker needs its own code
    vdiff = sorted({f"{p}@{'q' if b == q and q != e else 'e'}" for b in ((q, e) if q != e else (e,))
                    for p in _vpart_diffs(c, b)})
    attributed = code_ok or bool(vdiff)
    detail = {"e": e, "q": q, "earlier": c.E("markEvt", e), "later": c.L("markEvt", e),
              "missing": [r for r, _ in missing], "codes": codes_hit if code_ok else [], "vdiff": vdiff}
    return attributed, detail


class MarkerWindow:
    """Membership of [t - H - 1, t] in the marker-event disagreement set, bars before the later run's first bar
    included (R-65: 'for these windows, bars before the later run's first bar count as marker disagreements')."""

    def __init__(self, c: Comparison, marker_dis: Sequence[int]):
        self.c = c
        self.sorted = sorted(set(marker_dis))

    def cause(self, t: int) -> Optional[str]:
        lo = t - self.c.H - 1
        if lo < self.c.d:
            return f"pre-start (window from later bar {lo - self.c.d})"
        k = bisect.bisect_right(self.sorted, t)              # the nearest marker disagreement at or before t
        if k and self.sorted[k - 1] >= lo:
            return f"marker@{self.sorted[k - 1]}"
        return None


@dataclass
class TargetAttribution:
    """What the target hook returns: the attributed bars (earlier-run index -> cause) and any extra gates the target
    ruling adds (name -> {"pass": bool, ...}; e.g. the draft ruling's 2% cap)."""
    attributed: Dict[int, str] = field(default_factory=dict)
    gates: Dict[str, Dict[str, Any]] = field(default_factory=dict)


def attribute_targets(c: Comparison, name: str, dis: Sequence[int]) -> TargetAttribution:
    """TODO(S9 milestone T5 target ruling): the target-class attribution.

    In force here: R-65 / DEV-49 "Targets: the strict 2·H rule is unchanged", so no target disagreement is
    attributed and every one counts against `bars_to_converge` <= 2·H. This is a PLACEHOLDER (TARGET_RULE,
    TARGET_RULE_FINAL = False). The ruling was not in ARCH when this tool was started; ARCH §20.2 R-67 / R-68 /
    R-69 and VALIDATION_PLAN DEV-50 were being written while it was finished (2026-12-11). Implement them here only:
      - target prices (tgtUp, tgtDn), R-67 typed provenance attribution: causes W (later bar j < 13), P (a selection
        input of either run on j or j - 1 with window start wS < T0 that differs between the runs and is live by the
        holding run's own bars), U (a recorded threshold decision whose outcome differs only through the seeded units;
        units recomputed from OHLC), S (<= 2 bars after an attributed bar of the same episode); fail-closed; a cap
        gate: attributed bars other than W <= 2% of the compared bars j >= 13, per plot and run pair (return it in
        `gates`); SUT-R offsets 0, 5,000, 20,000 and 5,003;
      - distance plots (dUp, dDn), R-68 seed-law class: on a bar where the side's target disagrees, the target's
        verdict; else attributed iff the numerator identity X·U holds (1e-9), the unit difference follows its RMA
        recursion (alpha 13/14 for ATR14) and j < n* (ceiling 324 for ATR14).
    The fields evaluated here are processed in OUTPUTS["targets"] order (prices first) and each result is stored in
    `c.target_results[name]`, so a distance plot can read its side's price attribution. `c` gives both aligned
    records (c.E / c.L, c.d, c.N, c.H, c.mode, times); `dis` are the disagreeing bars (earlier-run index). R-67 / R-68
    need per-bar exports SUT-R does not record yet (selection inputs with key, wS, kind, state and price; a near-set
    per side; decision records; ATR200; OHLC): notes/start_point.md ECR-2.
    """
    return TargetAttribution()


# =====================================================================================================================
# 5. Statistics and verdicts
# =====================================================================================================================


def episodes(bars: Sequence[int]) -> Tuple[int, int]:
    """(number of runs of consecutive bars, longest run)."""
    n = longest = cur = 0
    prev = None
    for b in sorted(bars):
        if prev is not None and b == prev + 1:
            cur += 1
        else:
            n += 1
            cur = 1
        longest = max(longest, cur)
        prev = b
    return n, longest


def _btc(c: Comparison, bars: Sequence[int]) -> int:
    """bars_to_converge (harness): last disagreeing bar + 1 - the later start; 0 without disagreements."""
    return (max(bars) + 1 - c.d) if bars else 0


def _group(c: Comparison, bars: Sequence[int]) -> Dict[str, Any]:
    n_ep, longest = episodes(bars)
    return {"n": len(bars), "bars_to_converge": _btc(c, bars), "episodes": n_ep, "longest": longest,
            "first": None if not bars else {"i": min(bars), "j": c.j(min(bars))},
            "last": None if not bars else {"i": max(bars), "j": c.j(max(bars))}}


def _tail(c: Comparison, dis: Sequence[int]) -> Dict[str, Any]:
    n = c.N - c.tail_lo
    bad = sum(1 for i in dis if i >= c.tail_lo)
    ok = n > 0 and Fraction(n - bad, n) >= Fraction(str(c.min_agree))     # exact share (SP-8)
    return {"tail_compared": n, "tail_full": n >= c.tail, "tail_mismatches": bad,
            "tail_agree_pct": None if n == 0 else round(100.0 * (n - bad) / n, 4), "tail_pass": ok}


def series_report(c: Comparison, name: str, dis: Sequence[int], attributed: Mapping[int, str],
                  gates: Optional[Mapping[str, Mapping[str, Any]]] = None, details: int = 0,
                  extra: Optional[Mapping[int, Any]] = None) -> Dict[str, Any]:
    dis = sorted(dis)
    att = sorted(i for i in dis if i in attributed)
    un = [i for i in dis if i not in attributed]
    causes: Dict[str, int] = {}
    for i in att:
        k = attributed[i].split("@")[0].split(" (")[0]
        causes[k] = causes.get(k, 0) + 1
    r: Dict[str, Any] = {"field": name, "compared": c.N - c.d, "mismatches": len(dis),
                         "agree_pct": round(100.0 * (c.N - c.d - len(dis)) / (c.N - c.d), 4)}
    r.update(_tail(c, dis))
    r["bars_to_converge_all"] = _btc(c, dis)
    r["attributed"] = {**_group(c, att), "causes": causes}
    r["unattributed"] = _group(c, un)
    r["converge_pass"] = r["unattributed"]["bars_to_converge"] <= c.two_h
    r["gates"] = {k: dict(v) for k, v in (gates or {}).items()}
    r["pass"] = bool(r["tail_pass"] and r["converge_pass"] and all(bool(g.get("pass")) for g in r["gates"].values()))
    if details:
        rows = []
        for i in dis[:details]:
            row = {"i": i, "j": c.j(i), "earlier": c.E(name, i), "later": c.L(name, i),
                   "attributed": attributed.get(i)}
            if extra and i in extra:
                row["detail"] = extra[i]
            rows.append(row)
        r["disagreements"] = rows
    return r


def _identity(c: Comparison, names: Sequence[str]) -> Dict[str, Any]:
    """Identity over the tail window (W9 / DEV-48 'identical on the last 1,000 bars')."""
    out: Dict[str, Any] = {}
    for name in names:
        dis = c.disagreements(name, lo=c.tail_lo)
        n = c.N - c.tail_lo
        out[name] = {"tail_compared": n, "tail_mismatches": len(dis),
                     "tail_agree_pct": None if n == 0 else round(100.0 * (n - len(dis)) / n, 4),
                     "last_differing": None if not dis else {"i": dis[-1], "j": c.j(dis[-1])},
                     "identical": not dis}
    return out


def check(early: Any, late: Any, *, offset: Optional[int] = None, H: Optional[int] = None,
          mode: Optional[str] = None, range_needed: Optional[str] = None, w_cal: Optional[int] = None,
          tail: int = TAIL, min_agree: float = MIN_AGREE, tol: float = TOL,
          target_fields: Optional[Sequence[str]] = None, codes: Optional[Codes] = None,
          report_fields: Sequence[str] = (), identity: bool = True, details: int = 0,
          title_map: Optional[Mapping[str, str]] = None,
          target_hook: Optional[Callable[[Comparison, str, Sequence[int]], TargetAttribution]] = None
          ) -> Dict[str, Any]:
    """Compare two runs under R-65 / DEV-49. `early` / `late` are paths or dicts (see load_run). H, mode,
    range_needed and w_cal override the runs' meta (which must agree). Returns the report dict."""
    e = early if isinstance(early, Run) else load_run(early, "earlier", title_map)
    lt = late if isinstance(late, Run) else load_run(late, "later", title_map)
    e.label, lt.label = e.label or "earlier", lt.label or "later"

    def pick(arg: Any, a: Any, b: Any, what: str) -> Any:
        if arg is not None:
            return arg
        if a is not None and b is not None and a != b:
            raise InputError(f"the runs disagree on {what}: {a!r} vs {b!r}")
        return a if a is not None else b

    H_ = pick(H, e.H, lt.H, "H")
    if H_ is None or int(H_) < 1:
        raise InputError("H is unknown: pass H (the runs' meta has none)")
    mode_ = _norm_mode(pick(_norm_mode(mode), e.mode, lt.mode, "mode"))
    if mode_ is None:
        raise InputError("the operating mode is unknown: pass mode FAST or BALANCED")
    rn = _norm_range(pick(_norm_range(range_needed), e.range_needed, lt.range_needed, "Range needed")) or RANGE_PROV
    wc = pick(w_cal, e.w_cal, lt.w_cal, "W_cal")
    c = Comparison(e, lt, offset=offset, H=int(H_), mode=mode_, range_needed=rn, w_cal=None if wc is None else int(wc),
                   tail=int(tail), min_agree=float(min_agree), tol=float(tol), codes=codes or Codes())
    tfields = tuple(target_fields) if target_fields is not None else OUTPUTS["targets"]
    outputs = dict(OUTPUTS, targets=tfields)
    c.need(*(f for fs in outputs.values() for f in fs), *AUX_FIELDS)
    hook = target_hook or attribute_targets
    c.target_results = {}

    # ---- marker events --------------------------------------------------------------------------------------------
    mk = c.disagreements("markEvt")
    mk_attr: Dict[int, str] = {}
    mk_detail: Dict[int, Any] = {}
    for b in mk:
        ok, det = attribute_marker(c, b)
        mk_detail[b] = det
        if ok:
            mk_attr[b] = (det["codes"] or det["vdiff"])[0]
    win = MarkerWindow(c, mk)

    rep: Dict[str, Any] = {}
    rep["marker"] = {"series": {"markEvt": series_report(c, "markEvt", mk, mk_attr, details=details,
                                                         extra=mk_detail)}}
    # ---- state ------------------------------------------------------------------------------------------------------
    st = c.disagreements("sgState")
    st_attr = {t: cause for t in st for cause in [win.cause(t)] if cause}
    rep["state"] = {"series": {"sgState": series_report(c, "sgState", st, st_attr, details=details)}}
    # ---- stop and CRR′ ----------------------------------------------------------------------------------------------
    for out_name, fname in (("stop", "stop"), ("crrP", "crrP")):
        dis = c.disagreements(fname)
        att = {}
        for t in dis:
            cause = win.cause(t) if c.live(t) else None
            if cause:
                att[t] = "LIVE+" + cause
        rep[out_name] = {"series": {fname: series_report(c, fname, dis, att, details=details)}}
    # ---- targets (the hook; strict placeholder until the T5 ruling) --------------------------------------------------
    tg: Dict[str, Any] = {}
    for fname in tfields:
        dis = c.disagreements(fname)
        ta = hook(c, fname, dis)
        if not isinstance(ta, TargetAttribution):
            raise TypeError("the target hook must return TargetAttribution")
        dset = set(dis)
        bad = [i for i in ta.attributed if i not in dset]
        if bad:
            raise ValueError(f"the target hook attributed bars that do not disagree: {bad[:5]}")
        c.target_results[fname] = ta
        tg[fname] = series_report(c, fname, dis, ta.attributed, ta.gates, details=details)
    rep["targets"] = {"series": tg}
    for v in rep.values():
        v["pass"] = all(s["pass"] for s in v["series"].values())

    # ---- report-only fields (no attribution, not gated) -------------------------------------------------------------
    extra_rep = {}
    for fname in report_fields:
        c.need(fname)
        dis = c.disagreements(fname)
        r = series_report(c, fname, dis, {}, details=0)
        r.pop("pass"), r.pop("converge_pass")
        extra_rep[fname] = r

    # ---- preconditions and the identity checks (P6-S1 procedure, W9, DEV-48) -----------------------------------------
    after = c.N - c.d
    need_len = None if c.w_cal is None else c.w_cal + c.H + WARMUP_BARS
    pre = {"bars_after_later_start": after, "required": need_len,
           "length_met": None if need_len is None else after >= need_len,
           "tail_full": (c.N - c.tail_lo) >= c.tail}
    ident: Dict[str, Any] = {}
    if identity:
        c.need(*DS_FIELDS, K4_FIELD)
        ds = _identity(c, DS_FIELDS)
        ident["drawScore"] = {"series": ds, "pass": all(v["identical"] for v in ds.values())}
        k4 = _identity(c, (K4_FIELD,))[K4_FIELD]
        before = c.tail_lo - c.d            # bars the later run holds before the window (the earlier holds more)
        k4_need = None if c.w_cal is None else 2 * c.w_cal + c.H + WARMUP_BARS
        run_k4 = k4_need is not None and before >= k4_need and pre["tail_full"]
        ident["k4On"] = {**k4, "bars_before_window": before, "required": k4_need,
                         "status": ("PASS" if k4["identical"] else "FAIL") if run_k4 else "NOT RUN",
                         "why_not_run": None if run_k4 else ("W_cal unknown" if k4_need is None else
                                                             "fewer than 2·W_cal + H + 513 bars before the window"
                                                             if before < k4_need else "tail window not full")}

    failed = [k for k, v in rep.items() if not v["pass"]]
    if identity and not ident["drawScore"]["pass"]:
        failed.append("drawScore")
    if identity and ident["k4On"]["status"] == "FAIL":
        failed.append("k4On")
    incomplete = []
    if pre["length_met"] is False:
        incomplete.append(f"fewer than W_cal + H + 513 = {need_len} bars after the later start ({after})")
    if pre["length_met"] is None:
        incomplete.append("W_cal unknown: the P6-S1 length precondition is not checked")
    if not pre["tail_full"]:
        incomplete.append(f"tail window holds {c.N - c.tail_lo} < {c.tail} bars")
    if identity and ident["k4On"]["status"] == "NOT RUN":
        incomplete.append("K4 identity NOT RUN (" + ident["k4On"]["why_not_run"] + "; DEV-48: never counted as passed)")
    verdict = "FAIL" if failed else ("INCOMPLETE" if incomplete else "PASS")

    return {"tool": "start_point_check", "version": TOOL_VERSION, "rule": RULE,
            "target_rule": (TARGET_RULE if hook is attribute_targets
                            else (getattr(hook, "__doc__", None) or "custom hook")),
            "target_rule_final": TARGET_RULE_FINAL if hook is attribute_targets else None,
            "params": {"offset": c.d, "earlier_bars": e.n, "later_bars": lt.n, "compared_from": c.d, "compared_to": c.N,
                       "H": c.H, "two_H": c.two_h, "mode": c.mode, "range_needed": c.range_needed, "W_cal": c.w_cal,
                       "tail": c.tail, "tail_from": c.tail_lo, "min_agree": c.min_agree, "tol": c.tol,
                       "attr_codes": sorted(ATTR_CODES), "vstate_block": sorted(c.codes.vstate_block),
                       "cone_allowed": sorted(c.cone_allowed), "target_fields": list(tfields)},
            "preconditions": pre, "outputs": rep, "identity": ident, "report_only": extra_rep,
            "failed": failed, "incomplete": incomplete, "verdict": verdict}


# =====================================================================================================================
# 6. CLI
# =====================================================================================================================


def clean(o: Any) -> Any:
    """The report with NaN as null (strict JSON)."""
    if isinstance(o, float) and math.isnan(o):
        return None
    if isinstance(o, Mapping):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def summary(r: Mapping[str, Any]) -> str:
    p = r["params"]
    lines = [f"start-point check (R-65 / DEV-49): later run starts {p['offset']} bars later; compared bars "
             f"{p['compared_from']}..{p['compared_to'] - 1}; H = {p['H']} (2·H = {p['two_H']}), {p['mode']}, "
             f"Range needed = {p['range_needed']}; tail = last {p['tail']} bars from {p['tail_from']}",
             "target rule: " + ("custom hook" if r["target_rule_final"] is None else "final" if r["target_rule_final"]
                                else "PLACEHOLDER (strict 2·H; T5 ruling pending)")]
    for out, v in r["outputs"].items():
        for name, s in v["series"].items():
            a, u = s["attributed"], s["unattributed"]
            lines.append(f"  {out:8s} {name:9s} {'PASS' if s['pass'] else 'FAIL'} | tail {s['tail_agree_pct']}% "
                         f"({s['tail_mismatches']}/{s['tail_compared']}) | btc all {s['bars_to_converge_all']} | "
                         f"unattributed n {u['n']} btc {u['bars_to_converge']} | attributed n {a['n']} btc "
                         f"{a['bars_to_converge']} ep {a['episodes']} longest {a['longest']} {a['causes']}"
                         + "".join(f" | gate {k}: {'PASS' if g.get('pass') else 'FAIL'}"
                                   for k, g in s["gates"].items()))
    for k, v in (r.get("identity") or {}).items():
        if k == "k4On":
            lines.append(f"  identity k4On      {v['status']} | tail mismatches {v['tail_mismatches']} | "
                         f"bars before window {v['bars_before_window']} (need {v['required']})")
        else:
            lines.append(f"  identity {k:9s} {'PASS' if v['pass'] else 'FAIL'} | " + ", ".join(
                f"{n}: {s['tail_mismatches']} mismatches" for n, s in v["series"].items()))
    for name, s in (r.get("report_only") or {}).items():
        lines.append(f"  report   {name:9s} tail {s['tail_agree_pct']}% | btc all {s['bars_to_converge_all']}")
    lines.append(f"VERDICT {r['verdict']}" + (f" | failed: {', '.join(r['failed'])}" if r["failed"] else "")
                 + (f" | incomplete: {'; '.join(r['incomplete'])}" if r["incomplete"] else ""))
    return "\n".join(lines)


def _ints(s: Optional[str]) -> Optional[frozenset]:
    return None if s is None else frozenset(int(x) for x in s.split(",") if x.strip())


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="P6-S1 / VP-R3 start-point checker (ARCH §20.2 R-65, VP DEV-49)")
    ap.add_argument("earlier", help="run from the earlier start (.json / .json.gz)")
    ap.add_argument("later", help="run from the later start (.json / .json.gz)")
    ap.add_argument("--offset", type=int, help="later start - earlier start, in chart bars (else meta.skip or times)")
    ap.add_argument("--H", type=int, help="horizon H (else meta.H)")
    ap.add_argument("--mode", choices=["FAST", "BALANCED"], help="operating mode (else meta.mode)")
    ap.add_argument("--range-needed", help="'Provisional allowed' (default) or 'Full' (else meta.inputs.rangeNeeded)")
    ap.add_argument("--w-cal", type=int, help="W_cal (else meta.hc.W_cal); needed for the length and K4 rules")
    ap.add_argument("--tail", type=int, default=TAIL)
    ap.add_argument("--min-agree", type=float, default=MIN_AGREE)
    ap.add_argument("--tol", type=float, default=TOL)
    ap.add_argument("--target-fields", help="comma list (default tgtUp,tgtDn,dUp,dDn)")
    ap.add_argument("--vstate-block", help="vState numbers of EXPANDED and WARMUP (default R-73's; write --vstate-block=-1,2)")
    ap.add_argument("--cone-allowed", help="cone status numbers 'Range needed' allows (default 2,3; with Full 3)")
    ap.add_argument("--report-fields", default="", help="comma list of extra fields reported, not gated")
    ap.add_argument("--no-identity", action="store_true", help="skip the Draw Score and K4 identity checks")
    ap.add_argument("--details", type=int, default=0, help="list up to N disagreements per series")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    codes = Codes()
    if a.vstate_block:
        codes.vstate_block = _ints(a.vstate_block)
    if a.cone_allowed:
        codes.cone_allowed_prov = codes.cone_allowed_full = _ints(a.cone_allowed)
    try:
        r = check(a.earlier, a.later, offset=a.offset, H=a.H, mode=a.mode, range_needed=a.range_needed,
                  w_cal=a.w_cal, tail=a.tail, min_agree=a.min_agree, tol=a.tol,
                  target_fields=None if not a.target_fields else [x.strip() for x in a.target_fields.split(",")],
                  codes=codes, report_fields=[x.strip() for x in a.report_fields.split(",") if x.strip()],
                  identity=not a.no_identity, details=a.details)
    except (InputError, OSError, json.JSONDecodeError) as ex:
        print(f"start_point_check: input error: {ex}", file=sys.stderr)
        return 2
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(clean(r), fh, indent=1, default=str)
    if not a.quiet:
        print(summary(r))
    return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 3}[r["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
